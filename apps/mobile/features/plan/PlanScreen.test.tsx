// Plan week (screen 6). Holds the task's two screen-level negative controls: planning more sessions than the
// weekly target is refused in the UI ("over the target"), and no reschedule is offered once the slot has started
// ("after the slot started"). Also the states of UX-SPEC 5 (loading, inactive, empty, error, offline, locked),
// the partner's hidden plan before the lock (AC-3.1), the reschedule states (AC-3.4), the partner's answer and
// the check-in entry point. No case reaches a network: every API module is mocked. Since wp8-a11y-pass-2 every describe
// checks the state each test ends in with pass 1's helper (checkEachTest), the day chips' full spoken names and the
// iOS announcements (saved, reschedule sent, answered) are asserted, and the task's negative control 3 lives here: a
// control under 44 pt rendered on Plan week fails the helper.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor, within } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform, Pressable } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { MIN_TARGET } from '../../components/metrics';

import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest, expectAccessibleControls } from '../../lib/testing/a11y';
import {
  me,
  memberPlan,
  opaque,
  PACT_ID,
  pact,
  reschedule,
  session,
  twoMembers,
  USER_A,
  USER_B,
  week,
} from '../../lib/testing/fixtures';
import { nowMs } from './clock';
import PlanScreen from './PlanScreen';
import { TICK_MS } from './useNow';
import { localToInstant, slotText, weekdayLongText, weekdayText } from './week';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
jest.mock('../../lib/api/planning', () => ({
  ...jest.requireActual('../../lib/api/planning'),
  getCurrentWeek: jest.fn(),
  getWeek: jest.fn(),
  putWeekPlan: jest.fn(),
  requestReschedule: jest.fn(),
  respondReschedule: jest.fn(),
}));
jest.mock('./clock', () => ({ nowMs: jest.fn() }));
// The check-in panel has its own test (features/checkin/CheckInPanel.test.tsx); the mock makes where it is mounted visible.
jest.mock('./CheckInEntry', () => {
  const { Text } = jest.requireActual('react-native');
  return { CheckInEntry: ({ session }: { session: { id: string } }) => <Text testID={`checkin-${session.id}`} /> };
});

const BASE = 'http://api.synthetic.test';
const TZ = 'Europe/Copenhagen';
const NOW = Date.parse('2027-03-20T10:00:00Z');
const MINUTE = 60_000;
const bearer = opaque('access');
const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const api = planning as jest.Mocked<typeof planning>;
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

const activePact = () => pact({ status: 'active', members: twoMembers({ weekly_target: 3 }, { weekly_target: 3 }) });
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

/** A spy on iOS announcements, cleared first (jest-expo's AccessibilityInfo mock keeps calls from earlier tests). */
function onIos() {
  const os = jest.replaceProperty(Platform, 'OS', 'ios');
  const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
  announce.mockClear();
  return {
    announce,
    restore: () => {
      announce.mockRestore();
      os.restore();
    },
  };
}

/** A locked week 2027-03-22 with my three sessions (Tue, Thu, Sat) and my partner's given plan. */
function lockedWeek(mine = ownSessions(), theirs = memberPlan({ user_id: USER_B, planned: true, placed: 0 })) {
  return week({
    status: 'locked',
    locked_at: '2027-03-21T19:00:00Z',
    week_id: '00000000-0000-7000-8000-0000000000b1',
    plans: [memberPlan({ planned: true, sessions: mine }), theirs],
  });
}

const OWN = '00000000-0000-7000-8000-0000000000c1';
function ownSessions() {
  return [
    session({ id: OWN, slot_start_at: '2027-03-23T07:00:00Z', scheduled_day: '2027-03-23' }),
    session({ id: `${OWN.slice(0, -1)}2`, slot_start_at: '2027-03-25T16:00:00Z', scheduled_day: '2027-03-25' }),
    session({ id: `${OWN.slice(0, -1)}3`, slot_start_at: '2027-03-27T08:00:00Z', scheduled_day: '2027-03-27' }),
  ];
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(NOW);
  mockedList.mockResolvedValue([activePact()]);
  api.getCurrentWeek.mockResolvedValue(week());
  api.getWeek.mockRejectedValue(new ApiError('not-found', 'outside the pact', 404));
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed, loadMe: realLoadMe });
  await setLocale('da');
});

describe('Plan week: states', () => {
  checkEachTest();
  it('shows a skeleton while the pact loads', async () => {
    mockedList.mockReturnValue(new Promise(() => {}));
    await render(<PlanScreen />, { wrapper });
    expect(screen.getByTestId('plan-loading')).toBeTruthy();
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it('shows a skeleton while the week loads', async () => {
    api.getCurrentWeek.mockReturnValue(new Promise(() => {}));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(api.getCurrentWeek).toHaveBeenCalled());
    expect(screen.getByTestId('plan-loading')).toBeTruthy();
  });

  it.each(LOCALES)('a pact that is not active says so and asks nothing (%s)', async (locale, c) => {
    await setLocale(locale);
    mockedList.mockResolvedValue([pact({ members: twoMembers() })]);
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-inactive')).toBeTruthy());
    expect(screen.getByText(c.plan.inactive)).toBeTruthy();
    expect(api.getCurrentWeek).not.toHaveBeenCalled();
  });

  it.each(LOCALES)('empty: nothing planned yet, with the target (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    expect(screen.getByText(c.plan.empty)).toBeTruthy();
    expect(screen.getByText(c.plan.target_other.replace('{{count}}', '3'))).toBeTruthy();
    expect(api.getCurrentWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID);
    // A planning week shows no session rows and no check-in entry.
    expect(screen.queryByTestId(/^plan-session-/)).toBeNull();
    expect(screen.queryByTestId(/^checkin-/)).toBeNull();
  });

  it.each(LOCALES)('an error with nothing cached says so, and Retry reads again (%s)', async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockRejectedValueOnce(new ApiError('http', 'answered 500', 500));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-error')).toBeTruthy());
    expect(screen.getByText(c.plan.loadError)).toBeTruthy();
    await userEvent.setup().press(screen.getByRole('button', { name: c.retry }));
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
  });

  it.each(LOCALES)('offline says so with Retry (%s)', async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockRejectedValue(new ApiError('network', 'Network request failed'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-offline')).toBeTruthy());
    expect(screen.getByText(c.plan.offline)).toBeTruthy();
    expect(screen.getByRole('button', { name: c.retry })).toBeTruthy();
  });

  // Negative control (round-1 review, RT1): without the guard my own plan reads as my partner's.
  it.each(LOCALES)('my profile unread says so with Retry, and shows no plan under either name (%s)', async (locale, c) => {
    await setLocale(locale);
    const loadMe = jest.fn(async () => ({ ok: true }) as const);
    useSession.setState({ me: null, loadMe });
    api.getCurrentWeek.mockResolvedValue(
      week({ plans: [memberPlan({ planned: true, sessions: ownSessions() }), memberPlan({ user_id: USER_B })] }),
    );
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-me-unknown')).toBeTruthy());
    expect(screen.getByText(c.pactTerms.meUnknown)).toBeTruthy();
    expect(screen.queryByTestId('plan-partner-status')).toBeNull();
    expect(screen.queryByTestId(/^plan-planning-/)).toBeNull();
    expect(screen.queryByTestId('plan-locked')).toBeNull();
    await userEvent.setup().press(screen.getByRole('button', { name: c.retry }));
    expect(loadMe).toHaveBeenCalledTimes(1);
  });

  it("my profile unread in a locked week lists no session under my partner's name", async () => {
    useSession.setState({ me: null, loadMe: jest.fn(async () => ({ ok: true }) as const) });
    api.getCurrentWeek.mockResolvedValue(lockedWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-me-unknown')).toBeTruthy());
    expect(screen.queryByTestId('plan-partner')).toBeNull();
    expect(screen.queryByTestId(/^plan-session-/)).toBeNull();
  });

  // Negative control (round-1 review, RT2): a settled week is locked as the server reads it, never editable.
  it.each(['succeeded', 'failed'])('a %s week shows both plans read-only, with no planner', async (status) => {
    api.getCurrentWeek.mockResolvedValue({ ...lockedWeek(), status });
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-locked')).toBeTruthy());
    expect(screen.queryByTestId(/^plan-planning-/)).toBeNull();
    expect(screen.queryByTestId('plan-save')).toBeNull();
    for (const s of ownSessions()) expect(screen.getByTestId(`plan-session-${s.id}`)).toBeTruthy();
    // A settled week offers no move (the server moves only in a locked week).
    expect(screen.queryByTestId(/^plan-reschedule-/)).toBeNull();
  });

  it.each(LOCALES)('before the lock the partner plan shows only that it exists (AC-3.1, %s)', async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockResolvedValue(
      week({ plans: [memberPlan(), memberPlan({ user_id: USER_B, planned: true, sessions_visible: false, source: null })] }),
    );
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-partner-status')).toBeTruthy());
    expect(screen.getByText(c.plan.partnerPlanned.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    expect(screen.queryByTestId(/^plan-session-/)).toBeNull();
  });

  it('says when the partner has not planned yet, and when the plan locks', async () => {
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-partner-status')).toBeTruthy());
    expect(screen.getByText(da.plan.partnerNotYet.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    const time = slotText('2027-03-21T19:00:00Z', TZ, 'da');
    expect(screen.getByText(da.plan.locksAt.replace('{{time}}', time))).toBeTruthy();
  });

  it.each(LOCALES)('locked: both plans, and the partner shortfall in plain words (W6 decision 8, %s)', async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockResolvedValue(lockedWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-locked')).toBeTruthy());
    expect(screen.getByText(c.plan.lockedNote)).toBeTruthy();
    for (const s of ownSessions()) expect(screen.getByTestId(`plan-session-${s.id}`)).toBeTruthy();
    expect(screen.getByText(slotText('2027-03-23T07:00:00Z', TZ, locale))).toBeTruthy();
    expect(
      screen.getByText(
        c.plan.partnerShortfall.replace('{{name}}', 'user-synthetic-b').replace('{{placed}}', '0').replace('{{target}}', '3'),
      ),
    ).toBeTruthy();
    // The next week is outside the pact here (404): it says so.
    await waitFor(() => expect(screen.getByTestId('plan-no-next-week')).toBeTruthy());
    expect(api.getWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-29');
  });

  it('locked with the partner sessions visible shows them, and offers the next week to plan', async () => {
    const theirs = memberPlan({
      user_id: USER_B,
      planned: true,
      placed: null,
      sessions: [session({ id: 'partner-1', user_id: USER_B, slot_start_at: '2027-03-24T17:00:00Z' })],
      weekly_target: 1,
    });
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), theirs));
    api.getWeek.mockResolvedValue(week({ week_start: '2027-03-29', locks_at: '2027-03-28T18:00:00Z' }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-session-partner-1')).toBeTruthy());
    expect(screen.queryByTestId('plan-partner-shortfall')).toBeNull();
    await waitFor(() => expect(screen.getByTestId('plan-planning-2027-03-29')).toBeTruthy());
    expect(screen.getByText(da.plan.nextWeek)).toBeTruthy();
  });
});

describe('Plan week: planning the week', () => {
  checkEachTest();
  it('saves exactly the target, as the pact-zone instants with the default label', async () => {
    api.putWeekPlan.mockResolvedValue(week());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    await press('plan-day-2027-03-22');
    await press('plan-time-1080');
    await press('plan-day-2027-03-24');
    await press('plan-day-2027-03-26');
    await press('plan-save');
    await waitFor(() => expect(api.putWeekPlan).toHaveBeenCalledTimes(1));
    expect(api.putWeekPlan).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-22', [
      { start_at: localToInstant('2027-03-22', 1080, TZ), label: da.plan.defaultLabel, tags: [] },
      { start_at: localToInstant('2027-03-24', 300, TZ), label: da.plan.defaultLabel, tags: [] },
      { start_at: localToInstant('2027-03-26', 300, TZ), label: da.plan.defaultLabel, tags: [] },
    ]);
    expect(localToInstant('2027-03-22', 1080, TZ)).toBe('2027-03-22T17:00:00Z');
    await waitFor(() => expect(screen.getByTestId('plan-saved')).toBeTruthy());
    expect(screen.getByText(da.plan.saved)).toBeTruthy();
  });

  it('names each day chip in full while it shows the short day, and adds the time once chosen (wp8-a11y-pass-2)', async () => {
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    const day = '2027-03-22';
    const chip = screen.getByTestId(`plan-day-${day}`);
    expect(chip.props.accessibilityLabel).toBe(weekdayLongText(day, 'da'));
    expect(within(chip).getByText(weekdayText(day, 'da'))).toBeTruthy();
    await press(`plan-day-${day}`);
    await press('plan-time-1080');
    const chosen = screen.getByTestId(`plan-day-${day}`);
    expect(chosen.props.accessibilityLabel).toBe(`${weekdayLongText(day, 'da')} 18:00`);
    expect(within(chosen).getByText(`${weekdayText(day, 'da')} 18:00`)).toBeTruthy();
    // A time chip's name is its clock time.
    expect(screen.getByTestId('plan-time-1080').props.accessibilityLabel).toBe('18:00');
  });

  it('on iOS, speaks the saved line once when it appears, and nothing on mount (wp8-a11y-pass-2)', async () => {
    const ios = onIos();
    api.putWeekPlan.mockResolvedValue(week());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    await press('plan-day-2027-03-22');
    await press('plan-day-2027-03-24');
    await press('plan-day-2027-03-26');
    expect(ios.announce).not.toHaveBeenCalled();
    await press('plan-save');
    await waitFor(() => expect(screen.getByTestId('plan-saved')).toBeTruthy());
    expect(ios.announce).toHaveBeenCalledTimes(1);
    expect(ios.announce).toHaveBeenCalledWith(da.plan.saved);
    ios.restore();
  });

  it('shows a refused plan in plain words (409 two_on_one_day)', async () => {
    api.putWeekPlan.mockRejectedValue(new ApiError('http', 'answered 409', 409, 'two_on_one_day'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    for (const d of ['22', '23', '24']) await press(`plan-day-2027-03-${d}`);
    await press('plan-save');
    await waitFor(() => expect(screen.getByText(da.plan.refusal.two_on_one_day)).toBeTruthy());
  });

  it('starts from the plan already saved, and a second tap on the day shown unchooses it', async () => {
    api.getCurrentWeek.mockResolvedValue(
      week({ plans: [memberPlan({ planned: true, sessions: ownSessions() }), memberPlan({ user_id: USER_B })] }),
    );
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-chosen')).toBeTruthy());
    expect(screen.getByText(da.plan.chosen.replace('{{count}}', '3').replace('{{target}}', '3'))).toBeTruthy();
    expect(screen.queryByTestId('plan-empty')).toBeNull();
    await press('plan-day-2027-03-23');
    await press('plan-day-2027-03-23');
    expect(screen.getByText(da.plan.chosen.replace('{{count}}', '2').replace('{{target}}', '3'))).toBeTruthy();
  });

  // Negative control (round-1 review, RT13): a re-save rewrote every stored label and tag.
  it('a re-save keeps the label and tags of each slot it does not move, and a moved slot takes the default', async () => {
    const [first, second, third] = ownSessions();
    const saved = [
      { ...first, label: 'Run', tags: ['easy'] },
      { ...second, label: 'Swim', tags: ['pool', 'long'] },
      { ...third, label: 'Ride', tags: ['hills'] },
    ];
    api.getCurrentWeek.mockResolvedValue(
      week({ plans: [memberPlan({ planned: true, sessions: saved }), memberPlan({ user_id: USER_B })] }),
    );
    api.putWeekPlan.mockResolvedValue(week());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-chosen')).toBeTruthy());
    // Saturday 09:00 moves to Saturday 10:00; Tuesday and Thursday stay.
    await press('plan-day-2027-03-27');
    await press('plan-time-600');
    await press('plan-save');
    await waitFor(() => expect(api.putWeekPlan).toHaveBeenCalledTimes(1));
    expect(api.putWeekPlan.mock.calls[0][4]).toEqual([
      { start_at: localToInstant('2027-03-23', 480, TZ), label: 'Run', tags: ['easy'] },
      { start_at: localToInstant('2027-03-25', 1020, TZ), label: 'Swim', tags: ['pool', 'long'] },
      { start_at: localToInstant('2027-03-27', 600, TZ), label: da.plan.defaultLabel, tags: [] },
    ]);
  });

  // Negative control (task): planning more sessions than the weekly target is refused in the UI.
  it('refuses a day over the target: the chip is disabled and nothing is added', async () => {
    api.putWeekPlan.mockResolvedValue(week());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    for (const d of ['22', '23', '24']) await press(`plan-day-2027-03-${d}`);
    const fourth = screen.getByTestId('plan-day-2027-03-25');
    expect(fourth.props.accessibilityState).toMatchObject({ disabled: true, selected: false });
    await userEvent.setup().press(fourth);
    expect(screen.getByText(da.plan.chosen.replace('{{count}}', '3').replace('{{target}}', '3'))).toBeTruthy();
    expect(screen.getByTestId('plan-day-2027-03-25').props.accessibilityState).toMatchObject({ selected: false });
    expect(screen.getByText(da.plan.targetReached)).toBeTruthy();
    await press('plan-save');
    await waitFor(() => expect(api.putWeekPlan).toHaveBeenCalledTimes(1));
    expect(api.putWeekPlan.mock.calls[0][4]).toHaveLength(3);
  });

  it('refuses to save below the target: Save is disabled and nothing is sent', async () => {
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    for (const d of ['22', '23']) await press(`plan-day-2027-03-${d}`);
    const save = screen.getByTestId('plan-save');
    expect(save.props.accessibilityState).toMatchObject({ disabled: true });
    await userEvent.setup().press(save);
    expect(api.putWeekPlan).not.toHaveBeenCalled();
  });

  it('offers no day or time that has passed', async () => {
    // Wednesday 2027-03-24 12:00 local: Monday and Tuesday have passed, Wednesday morning too.
    mockedNow.mockReturnValue(Date.parse('2027-03-24T11:00:00Z'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    expect(screen.getByTestId('plan-day-2027-03-22').props.accessibilityState).toMatchObject({ disabled: true });
    expect(screen.getByTestId('plan-day-2027-03-23').props.accessibilityState).toMatchObject({ disabled: true });
    await press('plan-day-2027-03-24');
    expect(screen.getByTestId('plan-time-300').props.accessibilityState).toMatchObject({ disabled: true });
    expect(screen.getByTestId('plan-time-720').props.accessibilityState).toMatchObject({ disabled: true });
    expect(screen.getByTestId('plan-time-750').props.accessibilityState).toMatchObject({ disabled: false, selected: true });
  });
});

describe('Plan week: reschedule (AC-3.4)', () => {
  checkEachTest();
  const slot = Date.parse('2027-03-23T07:00:00Z');

  // Negative control (task): a reschedule offered after the slot has started fails this case.
  it.each([
    ['one minute before the slot', slot - MINUTE, true],
    ['at the slot start', slot, false],
    ['one minute after the slot start', slot + MINUTE, false],
  ])('after the slot started no reschedule is offered: %s', async (_when, now, offered) => {
    mockedNow.mockReturnValue(now);
    api.getCurrentWeek.mockResolvedValue(lockedWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${OWN}`)).toBeTruthy());
    expect(screen.queryByTestId(`plan-reschedule-${OWN}`) !== null).toBe(offered);
  });

  // Negative control (round-1 review, RT14): with nothing ticking, an open screen kept offering Move after the start.
  // Fake timers here only: the tick is an interval, and the clock itself stays the mocked nowMs.
  it('an open screen withdraws Move once the slot starts, at the next tick', async () => {
    jest.useFakeTimers();
    try {
      mockedNow.mockReturnValue(slot - MINUTE);
      api.getCurrentWeek.mockResolvedValue(lockedWeek());
      await render(<PlanScreen />, { wrapper });
      await waitFor(() => expect(screen.getByTestId(`plan-reschedule-${OWN}`)).toBeTruthy());
      mockedNow.mockReturnValue(slot);
      // Nothing re-renders the screen but the tick.
      expect(screen.getByTestId(`plan-reschedule-${OWN}`)).toBeTruthy();
      await act(async () => {
        jest.advanceTimersByTime(TICK_MS);
      });
      expect(screen.queryByTestId(`plan-reschedule-${OWN}`)).toBeNull();
    } finally {
      jest.useRealTimers();
    }
  });

  it('asks to move a session to a chosen day and time', async () => {
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    api.getCurrentWeek.mockResolvedValue(lockedWeek());
    api.requestReschedule.mockResolvedValue(session({ reschedule: reschedule() }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-reschedule-${OWN}`)).toBeTruthy());
    await press(`plan-reschedule-${OWN}`);
    // A day I already train on is not offered.
    expect(screen.queryByTestId('plan-move-day-2027-03-25')).toBeNull();
    const send = screen.getByTestId(`plan-reschedule-send-${OWN}`);
    expect(send.props.accessibilityState).toMatchObject({ disabled: true });
    await press('plan-move-day-2027-03-24');
    await press('plan-move-time-1020');
    await press(`plan-reschedule-send-${OWN}`);
    await waitFor(() => expect(api.requestReschedule).toHaveBeenCalledTimes(1));
    expect(api.requestReschedule).toHaveBeenCalledWith(BASE, bearer, OWN, '2027-03-24T16:00:00Z');
    await waitFor(() => expect(screen.getByText(da.plan.rescheduleSent)).toBeTruthy());
  });

  it('names the Move day chips in full, and on iOS speaks the sent line once, nothing on mount (wp8-a11y-pass-2)', async () => {
    const ios = onIos();
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    api.getCurrentWeek.mockResolvedValue(lockedWeek());
    api.requestReschedule.mockResolvedValue(session({ reschedule: reschedule() }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-reschedule-${OWN}`)).toBeTruthy());
    await press(`plan-reschedule-${OWN}`);
    const day = screen.getByTestId('plan-move-day-2027-03-24');
    expect(day.props.accessibilityLabel).toBe(weekdayLongText('2027-03-24', 'da'));
    expect(within(day).getByText(weekdayText('2027-03-24', 'da'))).toBeTruthy();
    await press('plan-move-day-2027-03-24');
    await press('plan-move-time-1020');
    expect(ios.announce).not.toHaveBeenCalled();
    await press(`plan-reschedule-send-${OWN}`);
    await waitFor(() => expect(screen.getByText(da.plan.rescheduleSent)).toBeTruthy());
    expect(ios.announce).toHaveBeenCalledTimes(1);
    expect(ios.announce).toHaveBeenCalledWith(da.plan.rescheduleSent);
    ios.restore();
  });

  it.each(LOCALES)('pending: the original time stands until the partner answers (%s)', async (locale, c) => {
    await setLocale(locale);
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    const [first, ...rest] = ownSessions();
    api.getCurrentWeek.mockResolvedValue(lockedWeek([{ ...first, reschedule: reschedule() }, ...rest]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${OWN}`)).toBeTruthy());
    expect(screen.getByText(slotText(first.slot_start_at, TZ, locale))).toBeTruthy();
    const pending = c.plan.reschedulePending
      .replace('{{name}}', 'user-synthetic-b')
      .replace('{{time}}', slotText('2027-03-24T16:00:00Z', TZ, locale));
    expect(screen.getByText(pending)).toBeTruthy();
    expect(screen.queryByTestId(`plan-reschedule-${OWN}`)).toBeNull();
  });

  it('approved: the moved time and the time it was', async () => {
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    const [first, ...rest] = ownSessions();
    const moved = {
      ...first,
      slot_start_at: '2027-03-24T16:00:00Z',
      rescheduled_from: first.slot_start_at,
      reschedule: reschedule({ status: 'approved', responded_by: USER_B, responded_at: '2027-03-22T09:00:00Z' }),
    };
    api.getCurrentWeek.mockResolvedValue(lockedWeek([moved, ...rest]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${OWN}`)).toBeTruthy());
    expect(screen.getByText(slotText('2027-03-24T16:00:00Z', TZ, 'da'))).toBeTruthy();
    expect(screen.getByText(da.plan.rescheduleApproved.replace('{{time}}', slotText(first.slot_start_at, TZ, 'da')))).toBeTruthy();
    // The approved request used the week's quota: no session is offered a move.
    expect(screen.queryByTestId(/^plan-reschedule-/)).toBeNull();
    expect(screen.getByTestId('plan-quota-used')).toBeTruthy();
  });

  it('declined: the original stands and the quota is free again', async () => {
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    const [first, ...rest] = ownSessions();
    api.getCurrentWeek.mockResolvedValue(lockedWeek([{ ...first, reschedule: reschedule({ status: 'declined' }) }, ...rest]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.plan.rescheduleDeclined)).toBeTruthy());
    expect(screen.getByTestId(`plan-reschedule-${OWN}`)).toBeTruthy();
    expect(screen.queryByTestId('plan-quota-used')).toBeNull();
  });

  it('with the quota used no second session is offered a move', async () => {
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    const [first, second, third] = ownSessions();
    api.getCurrentWeek.mockResolvedValue(lockedWeek([first, { ...second, reschedule: reschedule() }, third]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-quota-used')).toBeTruthy());
    expect(screen.queryByTestId(/^plan-reschedule-/)).toBeNull();
  });

  it('a refused move (409 slot_started) shows its words', async () => {
    mockedNow.mockReturnValue(slot - 60 * MINUTE);
    api.getCurrentWeek.mockResolvedValue(lockedWeek());
    api.requestReschedule.mockRejectedValue(new ApiError('http', 'answered 409', 409, 'slot_started'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-reschedule-${OWN}`)).toBeTruthy());
    await press(`plan-reschedule-${OWN}`);
    await press('plan-move-day-2027-03-24');
    await press('plan-move-time-1020');
    await press(`plan-reschedule-send-${OWN}`);
    await waitFor(() => expect(screen.getByText(da.plan.refusal.slot_started)).toBeTruthy());
  });
});

describe('Plan week: the partner answers, and the check-in entry point', () => {
  checkEachTest();
  const PARTNER = 'partner-session-1';
  const asked = () =>
    memberPlan({
      user_id: USER_B,
      planned: true,
      placed: null,
      sessions: [
        session({
          id: PARTNER,
          user_id: USER_B,
          slot_start_at: '2027-03-25T07:00:00Z',
          reschedule: reschedule({ requested_by: USER_B, new_start_at: '2027-03-26T07:00:00Z' }),
        }),
      ],
    });

  beforeEach(() => mockedNow.mockReturnValue(Date.parse('2027-03-22T10:00:00Z')));

  it.each(LOCALES)('a pending request on the partner session can be approved or declined (%s)', async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), asked()));
    api.respondReschedule.mockResolvedValue(session({ id: PARTNER, user_id: USER_B }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-approve-${PARTNER}`)).toBeTruthy());
    const ask = c.plan.answerPending
      .replace('{{name}}', 'user-synthetic-b')
      .replace('{{time}}', slotText('2027-03-26T07:00:00Z', TZ, locale));
    expect(screen.getByText(ask)).toBeTruthy();
    await press(`plan-approve-${PARTNER}`);
    await waitFor(() => expect(api.respondReschedule).toHaveBeenCalledWith(BASE, bearer, PARTNER, true));
  });

  // Negative control (round-1 review, RT3): the keys stayed live after an accepted answer until the refetch.
  it.each([
    ['approve', true],
    ['decline', false],
  ])('once my %s is accepted the answer keys go, before the refetch lands', async (key, approve) => {
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), asked()));
    api.respondReschedule.mockResolvedValue(session({ id: PARTNER, user_id: USER_B }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-${key}-${PARTNER}`)).toBeTruthy());
    // The refetch after the answer never lands here, so the row still holds the pending request.
    api.getCurrentWeek.mockReturnValue(new Promise(() => {}));
    await press(`plan-${key}-${PARTNER}`);
    await waitFor(() => expect(screen.getByTestId(`plan-sent-${PARTNER}`)).toBeTruthy());
    expect(api.respondReschedule).toHaveBeenCalledWith(BASE, bearer, PARTNER, approve);
    expect(screen.getByText(da.plan.answered)).toBeTruthy();
    expect(screen.queryByTestId(`plan-approve-${PARTNER}`)).toBeNull();
    expect(screen.queryByTestId(`plan-decline-${PARTNER}`)).toBeNull();
  });

  it('on iOS, an accepted answer speaks the answered line once, and nothing on mount (wp8-a11y-pass-2)', async () => {
    const ios = onIos();
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), asked()));
    api.respondReschedule.mockResolvedValue(session({ id: PARTNER, user_id: USER_B }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-approve-${PARTNER}`)).toBeTruthy());
    api.getCurrentWeek.mockReturnValue(new Promise(() => {}));
    expect(ios.announce).not.toHaveBeenCalled();
    await press(`plan-approve-${PARTNER}`);
    await waitFor(() => expect(screen.getByTestId(`plan-sent-${PARTNER}`)).toBeTruthy());
    expect(ios.announce).toHaveBeenCalledTimes(1);
    expect(ios.announce).toHaveBeenCalledWith(da.plan.answered);
    ios.restore();
  });

  it("a locked week's sub-titles are headers, in reading order (wp8-a11y-pass-2)", async () => {
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), asked()));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-locked')).toBeTruthy());
    const headers = screen.getAllByRole('header');
    const yours = headers.indexOf(screen.getByRole('header', { name: da.plan.yours }));
    const partners = headers.indexOf(
      screen.getByRole('header', { name: da.plan.partners.replace('{{name}}', 'user-synthetic-b') }),
    );
    expect(yours).toBeGreaterThan(-1);
    expect(partners).toBeGreaterThan(yours);
  });

  it('too late to approve: the original time stands (409 window_closed)', async () => {
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), asked()));
    api.respondReschedule.mockRejectedValue(new ApiError('http', 'answered 409', 409, 'window_closed'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-approve-${PARTNER}`)).toBeTruthy());
    await press(`plan-approve-${PARTNER}`);
    await waitFor(() => expect(screen.getByText(da.plan.refusal.window_closed)).toBeTruthy());
    expect(screen.getByText(slotText('2027-03-25T07:00:00Z', TZ, 'da'))).toBeTruthy();
  });

  it('no answer keys on my own pending request, nor once the partner session has started', async () => {
    const [first, ...rest] = ownSessions();
    api.getCurrentWeek.mockResolvedValue(lockedWeek([{ ...first, reschedule: reschedule() }, ...rest], asked()));
    mockedNow.mockReturnValue(Date.parse('2027-03-25T07:00:00Z'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${PARTNER}`)).toBeTruthy());
    expect(screen.queryByTestId(`plan-approve-${OWN}`)).toBeNull();
    expect(screen.queryByTestId(`plan-approve-${PARTNER}`)).toBeNull();
  });

  it('mounts the check-in entry on each of my planned sessions of a locked week, never on the partner row', async () => {
    api.getCurrentWeek.mockResolvedValue(lockedWeek(ownSessions(), asked()));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-locked')).toBeTruthy());
    for (const s of ownSessions()) expect(screen.getByTestId(`checkin-${s.id}`)).toBeTruthy();
    expect(screen.queryByTestId(`checkin-${PARTNER}`)).toBeNull();
  });
});

describe('Plan week: verdicts, progress and Verify (wp5-manual-checkin-mobile)', () => {
  checkEachTest();
  const ENDED = '2027-03-23T08:00:00Z';
  const done = (id: string, user: string, over: Partial<ReturnType<typeof session>>) =>
    session({ id, user_id: user, slot_start_at: '2027-03-23T07:00:00Z', started_at: '2027-03-23T07:00:00Z', ended_at: ENDED, check_in_mode: 'manual', ...over });
  const MY_SUB = 'my-submitted';
  const MY_OK = 'my-approved';
  const THEIR_SUB = 'their-submitted';
  const THEIR_AUTO = 'their-auto';
  const THEIR_DISPUTED = 'their-disputed';
  const THEIR_MISSED = 'their-missed';

  function verdictWeek() {
    return lockedWeek(
      [done(MY_SUB, USER_A, { status: 'submitted' }), done(MY_OK, USER_A, { status: 'verified', verdict_source: 'partner' })],
      memberPlan({
        user_id: USER_B,
        planned: true,
        placed: null,
        weekly_target: 3,
        sessions: [
          done(THEIR_SUB, USER_B, { status: 'submitted' }),
          done(THEIR_AUTO, USER_B, { status: 'verified', verdict_source: 'auto' }),
          done(THEIR_DISPUTED, USER_B, { status: 'disputed', dispute_reason: 'synthetic reason' }),
          done(THEIR_MISSED, USER_B, { status: 'missed', missed_reason: 'below_minimum' }),
        ],
      }),
    );
  }

  beforeEach(() => mockedNow.mockReturnValue(Date.parse('2027-03-23T10:00:00Z')));

  it.each(LOCALES)('every session of a locked week says its verdict (%s)', async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockResolvedValue(verdictWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`verdict-${MY_SUB}`)).toBeTruthy());
    const has = (id: string, text: string) => expect(within(screen.getByTestId(`verdict-${id}`)).getByText(text)).toBeTruthy();
    has(MY_SUB, c.checkin.state.submitted);
    has(MY_OK, c.checkin.state.approved);
    has(THEIR_SUB, c.checkin.state.submitted);
    has(THEIR_AUTO, c.checkin.state.autoApproved);
    has(THEIR_DISPUTED, c.checkin.state.disputed);
    has(THEIR_MISSED, c.checkin.state.missed);
    expect(screen.getByText(c.checkin.disputeReason.replace('{{reason}}', 'synthetic reason'))).toBeTruthy();
    expect(screen.getByText(c.checkin.missedReason.below_minimum)).toBeTruthy();
  });

  it("shows my progress and my partner's against the target, counting only verified sessions", async () => {
    api.getCurrentWeek.mockResolvedValue(verdictWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`progress-${USER_A}`)).toBeTruthy());
    const progress = (verified: number) => da.checkin.progress.replace('{{verified}}', String(verified)).replace('{{target}}', '3');
    expect(screen.getAllByText(progress(1))).toHaveLength(2);
    expect(screen.getAllByText(da.checkin.waiting_one.replace('{{count}}', '1'))).toHaveLength(2);
    expect(screen.getByTestId(`progress-${USER_B}`)).toBeTruthy();
  });

  it("my partner's submitted session offers Verify, which opens the verify view", async () => {
    api.getCurrentWeek.mockResolvedValue(verdictWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-verify-${THEIR_SUB}`)).toBeTruthy());
    await press(`plan-verify-${THEIR_SUB}`);
    expect(mockRouter.push).toHaveBeenCalledWith(`/verify/${THEIR_SUB}`);
    for (const id of [THEIR_AUTO, THEIR_DISPUTED, THEIR_MISSED]) expect(screen.queryByTestId(`plan-verify-${id}`)).toBeNull();
  });

  // Negative control 1 on Plan week: the owner is never offered a verdict on their own session. Approve and Dispute
  // live only on the verify view (VerifyScreen.test holds that half); here the only way to them is a Verify key, so
  // the whole screen must offer exactly my partner's one, never mine (round-2 review, RT6).
  it("my own submitted session offers no Verify key, and only my partner's submitted session does", async () => {
    api.getCurrentWeek.mockResolvedValue(verdictWeek());
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${MY_SUB}`)).toBeTruthy());
    expect(screen.queryByTestId(`plan-verify-${MY_SUB}`)).toBeNull();
    expect(screen.getAllByTestId(/^plan-verify-/).map((el) => el.props.testID)).toEqual([`plan-verify-${THEIR_SUB}`]);
    // My own rows of a locked week keep the check-in mount past planned, so the panel can show running and re-proof.
    expect(screen.getByTestId(`checkin-${MY_SUB}`)).toBeTruthy();
    expect(screen.queryByTestId(`checkin-${THEIR_SUB}`)).toBeNull();
  });

  it('once the verdict window has closed, Verify is no longer offered', async () => {
    api.getCurrentWeek.mockResolvedValue(verdictWeek());
    mockedNow.mockReturnValue(Date.parse('2027-03-24T08:00:00Z'));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${THEIR_SUB}`)).toBeTruthy());
    expect(screen.queryByTestId(`plan-verify-${THEIR_SUB}`)).toBeNull();
  });

  it('a planning week shows no verdict and no progress', async () => {
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    expect(screen.queryByTestId(/^verdict-/)).toBeNull();
    expect(screen.queryByTestId(/^progress-/)).toBeNull();
  });
});

describe('Plan week: rescue (wp5-rescue-mobile)', () => {
  checkEachTest();
  const MISS = 'their-missed';
  const MY_MISS = 'my-missed';
  const RESCUE = 'a-rescue';
  const missed = (id: string, user: string) =>
    session({ id, user_id: user, slot_start_at: '2027-03-22T07:00:00Z', status: 'missed', missed_reason: 'day_ended' });
  const rescueRow = (user: string, of: string, over: Partial<ReturnType<typeof session>> = {}) =>
    session({ id: RESCUE, user_id: user, status: 'due', label: '', slot_start_at: '2027-03-23T08:00:00Z', rescue_of: of, ...over });

  function rescueWeek(mine: ReturnType<typeof session>[], theirs: ReturnType<typeof session>[], rescues: ReturnType<typeof session>[]) {
    return {
      ...lockedWeek(mine, memberPlan({ user_id: USER_B, planned: true, placed: null, weekly_target: 3, sessions: theirs })),
      rescues,
    };
  }

  beforeEach(() => mockedNow.mockReturnValue(Date.parse('2027-03-23T09:00:00Z')));

  it.each(LOCALES)("my partner's open miss offers a secondary Rescue key that opens screen 19 (%s)", async (locale, c) => {
    await setLocale(locale);
    api.getCurrentWeek.mockResolvedValue(rescueWeek([], [missed(MISS, USER_B)], []));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-rescue-${MISS}`)).toBeTruthy());
    expect(within(screen.getByTestId(`plan-session-${MISS}`)).getByText(c.rescue.open)).toBeTruthy();
    expect(within(screen.getByTestId(`verdict-${MISS}`)).getByText(c.checkin.state.missed)).toBeTruthy();
    await press(`plan-rescue-${MISS}`);
    expect(mockRouter.push).toHaveBeenCalledWith(`/rescue/${MISS}`);
  });

  it('my own miss says my partner can rescue it, and offers me no Rescue key', async () => {
    api.getCurrentWeek.mockResolvedValue(rescueWeek([missed(MY_MISS, USER_A)], [], []));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-rescue-own-${MY_MISS}`)).toBeTruthy());
    expect(screen.getByText(da.rescue.own.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    expect(screen.queryByTestId(`plan-rescue-${MY_MISS}`)).toBeNull();
  });

  it('a claimed miss reads as being rescued, and my rescue row starts under Rescues', async () => {
    api.getCurrentWeek.mockResolvedValue(rescueWeek([], [missed(MISS, USER_B)], [rescueRow(USER_A, MISS)]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-rescues')).toBeTruthy());
    expect(screen.queryByTestId(`plan-rescue-${MISS}`)).toBeNull();
    expect(within(screen.getByTestId(`plan-session-${MISS}`)).getByText(da.rescue.beingRescued)).toBeTruthy();
    expect(within(screen.getByTestId('plan-rescues')).getByText(da.rescue.yourRescue)).toBeTruthy();
    expect(screen.getByTestId(`checkin-start-${RESCUE}`)).toBeTruthy();
    // The Rescues title is a header (wp8-a11y-pass-2).
    expect(within(screen.getByTestId('plan-rescues')).getByRole('header', { name: da.rescue.rescuesTitle })).toBeTruthy();
  });

  it("my partner's submitted rescue of my miss offers Verify under Rescues, never a Start", async () => {
    const submitted = rescueRow(USER_B, MY_MISS, {
      status: 'submitted',
      started_at: '2027-03-23T08:00:00Z',
      ended_at: '2027-03-23T08:45:00Z',
    });
    api.getCurrentWeek.mockResolvedValue(rescueWeek([missed(MY_MISS, USER_A)], [], [submitted]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`rescue-row-verify-${RESCUE}`)).toBeTruthy());
    expect(screen.getByText(da.rescue.partnerRescue.replace('{{name}}', 'user-synthetic-b'))).toBeTruthy();
    expect(screen.queryByTestId(`checkin-start-${RESCUE}`)).toBeNull();
    await press(`rescue-row-verify-${RESCUE}`);
    expect(mockRouter.push).toHaveBeenCalledWith(`/verify/${RESCUE}`);
  });

  it('with the week’s allowance used, an open miss says none is left and offers no Rescue key', async () => {
    const used = rescueRow(USER_A, 'another-miss', { status: 'missed' });
    api.getCurrentWeek.mockResolvedValue(rescueWeek([], [missed(MISS, USER_B)], [used]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${MISS}`)).toBeTruthy());
    expect(within(screen.getByTestId(`plan-session-${MISS}`)).getByText(da.rescue.noneLeft)).toBeTruthy();
    expect(screen.queryByTestId(`plan-rescue-${MISS}`)).toBeNull();
  });

  // Rework round 2, F-M1 (negative control): a closed week has waited out every rescue window, so nothing is offered.
  it.each(['succeeded', 'failed'] as const)('a %s week offers no Rescue key on an unrescued miss', async (status) => {
    api.getCurrentWeek.mockResolvedValue({ ...rescueWeek([], [missed(MISS, USER_B)], []), status, closed_at: '2027-03-29T09:00:00Z' });
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${MISS}`)).toBeTruthy());
    expect(screen.queryByTestId(`plan-rescue-${MISS}`)).toBeNull();
    expect(within(screen.getByTestId(`plan-session-${MISS}`)).queryByText(da.rescue.open)).toBeNull();
  });

  // Rework round 2, F-m2: the claim uses the allowance whatever becomes of the row; a rescue row itself missed leaves
  // the original missed, and it no longer says it is being rescued.
  it('a miss whose rescue row was itself missed no longer reads as being rescued', async () => {
    api.getCurrentWeek.mockResolvedValue(rescueWeek([], [missed(MISS, USER_B)], [rescueRow(USER_A, MISS, { status: 'missed' })]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`plan-session-${MISS}`)).toBeTruthy());
    expect(screen.queryByTestId(`plan-rescue-under-way-${MISS}`)).toBeNull();
    expect(within(screen.getByTestId(`plan-session-${MISS}`)).queryByText(da.rescue.beingRescued)).toBeNull();
    expect(screen.queryByTestId(`plan-rescue-${MISS}`)).toBeNull();
  });

  // Rework round 2, F-m4: a submitted rescue of my miss waits for my verdict, and my progress says so.
  it('a submitted rescue of my miss counts as waiting in my progress', async () => {
    const submitted = rescueRow(USER_B, MY_MISS, {
      status: 'submitted',
      started_at: '2027-03-23T08:00:00Z',
      ended_at: '2027-03-23T08:45:00Z',
    });
    api.getCurrentWeek.mockResolvedValue(rescueWeek([missed(MY_MISS, USER_A)], [], [submitted]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`progress-${USER_A}`)).toBeTruthy());
    expect(within(screen.getByTestId(`progress-${USER_A}`)).getByText(da.checkin.waiting_one.replace('{{count}}', '1'))).toBeTruthy();
  });

  it('a rescued original counts in its owner’s progress', async () => {
    const rescued = { ...missed(MISS, USER_B), status: 'rescued' as const };
    api.getCurrentWeek.mockResolvedValue(rescueWeek([], [rescued], [rescueRow(USER_A, MISS, { status: 'verified', verdict_source: 'partner' })]));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId(`progress-${USER_B}`)).toBeTruthy());
    const progress = da.checkin.progress.replace('{{verified}}', '1').replace('{{target}}', '3');
    expect(within(screen.getByTestId(`progress-${USER_B}`)).getByText(progress)).toBeTruthy();
  });
});

describe('Plan week: the recap link (wp6-streak-recap-mobile)', () => {
  checkEachTest();
  it.each(['succeeded', 'failed'])('a %s week before links to its recap at the top', async (status) => {
    api.getWeek.mockImplementation(async (_b, _t, _p, weekStart) => week({ week_start: weekStart, status }));
    await render(<PlanScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByTestId('recap-link'));
    expect(api.getWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-15');
    expect(mockRouter.push).toHaveBeenCalledWith('/recap/2027-03-15');
  });

  it('a week before still open has no recap link', async () => {
    api.getWeek.mockImplementation(async (_b, _t, _p, weekStart) => week({ week_start: weekStart, status: 'locked' }));
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(api.getWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID, '2027-03-15'));
    await waitFor(() => expect(screen.getByTestId('plan')).toBeTruthy());
    expect(screen.queryByTestId('recap-link')).toBeNull();
  });

  it('a week before the pact has no recap link', async () => {
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan')).toBeTruthy());
    await waitFor(() => expect(api.getWeek).toHaveBeenCalled());
    expect(screen.queryByTestId('recap-link')).toBeNull();
  });
});

// Negative control 3 (task, wp8-a11y-pass-2): a control under 44 pt rendered on Plan week fails the helper the
// describes above run after each test, while the week's own chips and keys pass it. Its own describe has no
// checkEachTest, so the throw is the assertion. The scratch label is a test literal, not app copy.
describe('accessibility negative control', () => {
  it('a 43 pt control on Plan week fails the helper, and the week alone passes', async () => {
    await render(<PlanScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    expect(() => expectAccessibleControls()).not.toThrow();
    screen.unmount();
    await render(
      <>
        <PlanScreen />
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="synthetic"
          style={{ minHeight: MIN_TARGET - 1 }}
          onPress={() => {}}
          testID="short"
        />
      </>,
      { wrapper },
    );
    await waitFor(() => expect(screen.getByTestId('plan-empty')).toBeTruthy());
    expect(() => expectAccessibleControls()).toThrow(/testID=short .*hit area 43 pt high, under 44/);
  });
});
