// Screen 19, the missed session and its rescue on the manual path. Holds the task's screen-level negative control: a
// claim refused because the week's rescues are used (409 `no_rescue_available`) says "No rescues left this week." in
// da and en (it fails when the screen loses that branch, since the refetched week here still shows the allowance
// left). Also: the owner of the miss never gets a Take key; the partner takes the rescue and then starts it as a
// session of its own; a failed claim offers Retry that sends again; the other refusals in their own words; the
// missed member opens the submitted rescue row's verdict; and the states of UX-SPEC 5. No case reaches a network.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { checkEachTest } from '../../lib/testing/a11y';
import * as checkin from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import * as rescueApi from '../../lib/api/rescue';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { me, memberPlan, opaque, pact, session, twoMembers, USER_A, USER_B, week } from '../../lib/testing/fixtures';
import { nowMs } from '../plan/clock';
import { slotText } from '../plan/week';
import RescueScreen from './RescueScreen';
import { RESCUE_WINDOW_HOURS } from './rules';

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
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
}));
jest.mock('../../lib/api/rescue', () => ({ ...jest.requireActual('../../lib/api/rescue'), rescueSession: jest.fn() }));
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const BASE = 'http://api.synthetic.test';
const MISSED_ID = 'synthetic-missed-1';
const RESCUE_ID = 'synthetic-rescue-1';
const bearer = opaque('access');
const mockedCheckin = checkin as jest.Mocked<typeof checkin>;
const mockedPlanning = planning as jest.Mocked<typeof planning>;
const mockedRescue = rescueApi as jest.Mocked<typeof rescueApi>;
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

async function setLocale(locale: 'da' | 'en') {
  await act(async () => {
    await useLocaleStore.getState().setLocale(locale);
  });
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

/** The missed session of `owner` (by default my partner B; I am A). */
function missed(owner = USER_B) {
  return session({ id: MISSED_ID, user_id: owner, status: 'missed', missed_reason: 'day_ended' });
}

/** A rescue row of `rescuer` for the missed session, claimed this morning. */
function rescueRow(rescuer = USER_A, over: Partial<ReturnType<typeof session>> = {}) {
  return session({
    id: RESCUE_ID,
    user_id: rescuer,
    status: 'due',
    label: '',
    slot_start_at: '2027-03-24T08:00:00Z',
    scheduled_day: '2027-03-24',
    rescue_of: MISSED_ID,
    ...over,
  });
}

/** The missed session's locked week, with its rescue rows. */
function lockedWeek(owner = USER_B, rescues: ReturnType<typeof session>[] = []) {
  return week({
    status: 'locked',
    plans: [
      memberPlan({ sessions: owner === USER_A ? [missed(USER_A)] : [] }),
      memberPlan({ user_id: USER_B, sessions: owner === USER_B ? [missed(USER_B)] : [] }),
    ],
    rescues,
  });
}

beforeEach(() => {
  jest.clearAllMocks();
  mockParams = { session: MISSED_ID };
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(Date.parse('2027-03-24T09:00:00Z'));
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers({ weekly_target: 3 }, { weekly_target: 3 }) })]);
  mockedCheckin.getSession.mockResolvedValue(missed());
  mockedPlanning.getWeek.mockResolvedValue(lockedWeek());
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed, loadMe: realLoadMe });
  await setLocale('da');
});

// The file's first case renders the screen cold in its worker; under the full parallel chain its first week read
// took longer than waitFor's default second (wp8-a11y-pass-1: 5 of 5 full runs, never alone or with fewer workers).
// Only that first wait gets more time; nothing else in the case changes.
const COLD_START_WAIT_MS = 5_000;

describe('rescue: negative control, the limit refusal', () => {
  checkEachTest();
  it.each(LOCALES)('a claim refused with no_rescue_available says no rescues are left (%s)', async (locale, c) => {
    await setLocale(locale);
    mockedRescue.rescueSession.mockRejectedValue(new ApiError('http', 'x', 409, 'no_rescue_available'));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy(), { timeout: COLD_START_WAIT_MS });

    await press('rescue-take');
    await waitFor(() => expect(screen.getByTestId('rescue-no-left')).toBeTruthy());
    expect(screen.getByText(c.rescue.noneLeft)).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
    expect(screen.queryByTestId('rescue-retry')).toBeNull();
  });

  it.each(LOCALES)('a week whose allowance is used shows the same words and no Take key (%s)', async (locale, c) => {
    await setLocale(locale);
    const other = rescueRow(USER_A, { id: 'synthetic-rescue-2', rescue_of: 'synthetic-missed-2', status: 'missed' });
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [other]));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-no-left')).toBeTruthy());
    expect(screen.getByText(c.rescue.noneLeft)).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
  });
});

describe('rescue: who may take it', () => {
  checkEachTest();
  it.each(LOCALES)('the owner of the miss reads that the partner can rescue it, and gets no Take key (%s)', async (locale, c) => {
    await setLocale(locale);
    mockedCheckin.getSession.mockResolvedValue(missed(USER_A));
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_A));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-own')).toBeTruthy());
    expect(screen.getByText(c.rescue.own.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
    expect(screen.queryByText(c.rescue.take)).toBeNull();
  });

  it.each(LOCALES)('the partner takes it: sending, then accepted with the rescue row’s Start (%s)', async (locale, c) => {
    await setLocale(locale);
    let answer: (row: ReturnType<typeof session>) => void = () => {};
    mockedRescue.rescueSession.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
    expect(mockedPlanning.getWeek).toHaveBeenCalledWith(BASE, bearer, missed().pact_id, missed().week_start);
    const time = slotText(missed().slot_start_at, 'Europe/Copenhagen', locale);
    expect(screen.getByText(c.rescue.missed.replace('{{name}}', 'user-synthetic-b').replace('{{time}}', time))).toBeTruthy();
    expect(screen.getByText(c.rescue.window.replace('{{hours}}', String(RESCUE_WINDOW_HOURS)))).toBeTruthy();
    await press('rescue-take');
    await waitFor(() => expect(screen.getByTestId('rescue-sending')).toBeTruthy());
    expect(screen.getByText(c.rescue.sending)).toBeTruthy();
    expect(mockedRescue.rescueSession).toHaveBeenCalledWith(BASE, bearer, MISSED_ID);
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [rescueRow()]));
    await act(async () => answer(rescueRow()));
    await waitFor(() => expect(screen.getByTestId('rescue-accepted')).toBeTruthy());
    expect(screen.getByText(c.rescue.acceptedMine)).toBeTruthy();
    expect(screen.getByTestId(`checkin-start-${RESCUE_ID}`)).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
  });

  it('on iOS, speaks Sending and then the accepted line once each, and nothing on mount (slice wp8-a11y-pass-1)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    let answer: (row: ReturnType<typeof session>) => void = () => {};
    mockedRescue.rescueSession.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
    expect(announce).not.toHaveBeenCalled();
    await press('rescue-take');
    await waitFor(() => expect(screen.getByTestId('rescue-sending')).toBeTruthy());
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenLastCalledWith(da.rescue.sending);
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [rescueRow()]));
    await act(async () => answer(rescueRow()));
    await waitFor(() => expect(screen.getByTestId('rescue-accepted')).toBeTruthy());
    expect(announce).toHaveBeenCalledTimes(2);
    expect(announce).toHaveBeenLastCalledWith(da.rescue.acceptedMine);
    announce.mockRestore();
    os.restore();
  });

  it('the rescuer starts the rescue row through the landed check-in call', async () => {
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [rescueRow()]));
    mockedCheckin.startSession.mockResolvedValue(rescueRow(USER_A, { status: 'live', started_at: '2027-03-24T09:00:00Z' }));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`checkin-start-${RESCUE_ID}`)).toBeTruthy());
    await press(`checkin-start-${RESCUE_ID}`);
    expect(mockedCheckin.startSession).toHaveBeenCalledWith(BASE, bearer, RESCUE_ID);
  });

  it('the owner of the miss sees who rescues it and opens the submitted rescue row to verify it', async () => {
    mockedCheckin.getSession.mockResolvedValue(missed(USER_A));
    const submitted = rescueRow(USER_B, {
      status: 'submitted',
      started_at: '2027-03-24T08:05:00Z',
      ended_at: '2027-03-24T08:50:00Z',
    });
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_A, [submitted]));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-accepted')).toBeTruthy());
    expect(screen.getByText(da.rescue.partnerRescue.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    // Submitted, the rescue is no longer under way: the row's verdict line says it waits (rework round 2, F-m1).
    expect(screen.queryByTestId('rescue-under-way')).toBeNull();
    expect(screen.queryByTestId(`checkin-start-${RESCUE_ID}`)).toBeNull();
    await press(`rescue-row-verify-${RESCUE_ID}`);
    expect(mockRouter.push).toHaveBeenCalledWith(`/verify/${RESCUE_ID}`);
  });
});

// Rework round 2, F-M1 (negative control): a week that reads closed has waited out every rescue window, so nothing is
// offered; this fails when rescueOfferFor stops reading the week's status.
describe('rescue: a closed week', () => {
  checkEachTest();
  it.each([
    ['succeeded', 'da', da],
    ['failed', 'en', en],
  ] as const)('a %s week offers no Take key and says the session is not open to rescue (%s)', async (status, locale, c) => {
    await setLocale(locale);
    mockedPlanning.getWeek.mockResolvedValue({ ...lockedWeek(), status, closed_at: '2027-03-29T09:00:00Z' });
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-not-open')).toBeTruthy());
    expect(screen.getByText(c.rescue.notOpen)).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
  });

  it('a closed week still shows the rescue row of a miss that was rescued', async () => {
    mockedPlanning.getWeek.mockResolvedValue({
      ...lockedWeek(USER_B, [rescueRow(USER_A, { status: 'verified', verdict_source: 'partner' })]),
      status: 'succeeded',
    });
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-accepted')).toBeTruthy());
    expect(screen.queryByTestId('rescue-take')).toBeNull();
  });
});

// Rework round 2, F-m1: the lead line says the rescue is under way only until the row is submitted.
describe('rescue: the accepted lead line follows the rescue row', () => {
  checkEachTest();
  it.each(['planned', 'due', 'live'] as const)('a %s rescue row is under way', async (status) => {
    const over = status === 'live' ? { started_at: '2027-03-24T08:30:00Z' } : {};
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [rescueRow(USER_A, { status, ...over })]));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-under-way')).toBeTruthy());
    expect(screen.getByText(da.rescue.acceptedMine)).toBeTruthy();
  });

  it.each(['submitted', 'verified', 'missed', 'disputed'] as const)('a %s rescue row is no longer under way', async (status) => {
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [rescueRow(USER_A, { status })]));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-accepted')).toBeTruthy());
    expect(screen.queryByTestId('rescue-under-way')).toBeNull();
    expect(screen.queryByText(da.rescue.acceptedMine)).toBeNull();
  });
});

// Rework round 2, F-m5: a Sunday miss rescued on the Monday after. The rescue row lives in the missed session's week,
// which stays locked while its rescue row is open (W7 rescue-api decision 8), so its Start holds after the week's
// last day.
describe('rescue: a claim made after the week’s last day', () => {
  checkEachTest();
  it('the rescuer can start a rescue row slotted on the Monday after the missed week', async () => {
    mockedCheckin.getSession.mockResolvedValue({
      ...missed(),
      scheduled_day: '2027-03-28',
      slot_start_at: '2027-03-28T17:00:00Z',
    });
    const monday = rescueRow(USER_A, { slot_start_at: '2027-03-29T08:00:00Z', scheduled_day: '2027-03-29' });
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [monday]));
    mockedNow.mockReturnValue(Date.parse('2027-03-29T09:00:00Z'));
    mockedCheckin.startSession.mockResolvedValue({ ...monday, status: 'live', started_at: '2027-03-29T09:00:00Z' });
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`checkin-start-${RESCUE_ID}`)).toBeTruthy());
    await press(`checkin-start-${RESCUE_ID}`);
    expect(mockedCheckin.startSession).toHaveBeenCalledWith(BASE, bearer, RESCUE_ID);
  });
});

describe('rescue: a failed claim', () => {
  checkEachTest();
  it.each(LOCALES)('offline says the offer was not sent, and Retry sends it again (%s)', async (locale, c) => {
    await setLocale(locale);
    mockedRescue.rescueSession.mockRejectedValueOnce(new ApiError('network', 'offline'));
    mockedRescue.rescueSession.mockResolvedValueOnce(rescueRow());
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
    await press('rescue-take');
    await waitFor(() => expect(screen.getByTestId('rescue-error')).toBeTruthy());
    expect(screen.getByText(c.rescue.error)).toBeTruthy();
    expect(screen.getByText(c.rescue.sendOffline)).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
    mockedPlanning.getWeek.mockResolvedValue(lockedWeek(USER_B, [rescueRow()]));
    await press('rescue-retry');
    await waitFor(() => expect(screen.getByTestId('rescue-accepted')).toBeTruthy());
    expect(mockedRescue.rescueSession).toHaveBeenCalledTimes(2);
  });

  it('a server not ready shows the error with Retry, without the offline line', async () => {
    mockedRescue.rescueSession.mockRejectedValue(new ApiError('unavailable', 'x', 503));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
    await press('rescue-take');
    await waitFor(() => expect(screen.getByTestId('rescue-error')).toBeTruthy());
    expect(screen.queryByText(da.rescue.sendOffline)).toBeNull();
    expect(screen.getByTestId('rescue-retry')).toBeTruthy();
  });

  it.each([
    ['window_closed', 'window_closed'],
    ['already_rescued', 'already_rescued'],
    ['not_rescuable', 'not_rescuable'],
    ['owner_cannot_rescue', 'owner_cannot_rescue'],
    ['pact_not_active', 'pact_not_active'],
  ] as const)('a %s refusal shows its own words and no Retry', async (code, key) => {
    mockedRescue.rescueSession.mockRejectedValue(new ApiError('http', 'x', 409, code));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
    await press('rescue-take');
    await waitFor(() => expect(screen.getByTestId('rescue-refused')).toBeTruthy());
    expect(screen.getByText(da.rescue.refusal[key])).toBeTruthy();
    expect(screen.queryByTestId('rescue-retry')).toBeNull();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
  });
});

describe('rescue: states (UX-SPEC 5)', () => {
  checkEachTest();
  it('shows a skeleton while the session loads', async () => {
    mockedCheckin.getSession.mockReturnValue(new Promise(() => {}));
    await render(<RescueScreen />, { wrapper });
    expect(screen.getByTestId('rescue-loading')).toBeTruthy();
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it('shows a skeleton while the week loads', async () => {
    mockedPlanning.getWeek.mockReturnValue(new Promise(() => {}));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-week-loading')).toBeTruthy());
  });

  it.each(LOCALES)('offline with nothing cached says so with Retry (%s)', async (locale, c) => {
    await setLocale(locale);
    mockedCheckin.getSession.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-offline')).toBeTruthy());
    expect(screen.getByText(c.rescue.offline)).toBeTruthy();
    mockedCheckin.getSession.mockResolvedValue(missed());
    await userEvent.setup().press(screen.getByText(c.retry));
    await waitFor(() => expect(screen.getByTestId('rescue')).toBeTruthy());
  });

  it('another load error says so with Retry', async () => {
    mockedCheckin.getSession.mockRejectedValue(new ApiError('http', 'x', 500));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-error-load')).toBeTruthy());
    expect(screen.getByText(da.rescue.loadError)).toBeTruthy();
  });

  it('a session that is not there says so, with a key to Today', async () => {
    mockedCheckin.getSession.mockRejectedValue(new ApiError('not-found', 'x', 404));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-not-found')).toBeTruthy());
    await userEvent.setup().press(screen.getByText(da.rescue.backToday));
    expect(mockRouter.replace).toHaveBeenCalledWith('/');
  });

  it('the week offline says so with Retry', async () => {
    mockedPlanning.getWeek.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-week-offline')).toBeTruthy());
    expect(screen.getByText(da.checkin.weekOffline)).toBeTruthy();
  });

  it.each(['submitted', 'verified', 'planned'] as const)('a %s session is not open to rescue, read from the session alone', async (status) => {
    mockedCheckin.getSession.mockResolvedValue(session({ id: MISSED_ID, user_id: USER_B, status }));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-not-open')).toBeTruthy());
    expect(screen.getByText(da.rescue.notOpen)).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
    expect(mockedPlanning.getWeek).not.toHaveBeenCalled();
  });

  it('a rescue row is not itself open to rescue', async () => {
    mockedCheckin.getSession.mockResolvedValue(rescueRow(USER_B, { status: 'missed' }));
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-not-open')).toBeTruthy());
  });

  it('a failed refresh keeps the session with the last-updated time', async () => {
    await render(<RescueScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('rescue-take')).toBeTruthy());
    mockedCheckin.getSession.mockRejectedValue(new ApiError('network', 'offline'));
    await act(async () => {
      await client.refetchQueries({ queryKey: ['session', MISSED_ID] });
    });
    await waitFor(() => expect(screen.getByTestId('rescue-stale')).toBeTruthy());
    expect(screen.getByTestId('rescue-take')).toBeTruthy();
  });

  it('my profile unread says so with Retry and offers nothing', async () => {
    const loadMe = jest.fn(async () => ({ ok: true }) as const);
    useSession.setState({ me: null, loadMe });
    await render(<RescueScreen />, { wrapper });
    expect(screen.getByTestId('rescue-me-unknown')).toBeTruthy();
    expect(screen.queryByTestId('rescue-take')).toBeNull();
    await userEvent.setup().press(screen.getByText(da.retry));
    expect(loadMe).toHaveBeenCalled();
    expect(mockedCheckin.getSession).not.toHaveBeenCalled();
  });
});
