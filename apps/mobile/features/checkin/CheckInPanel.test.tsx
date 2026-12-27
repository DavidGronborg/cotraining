// The owner's manual check-in on a Plan week row: Start in the window and nowhere else, the running state with End
// and the below-minimum warning, the refusals and offline in plain words, the one re-proof of a disputed session,
// and no panel on my partner's row. No case reaches a network: the check-in api is mocked.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform, StyleSheet } from 'react-native';

import '../../lib/i18n';
import { checkEachTest } from '../../lib/testing/a11y';
import * as api from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import type { PlannedSession } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { opaque, PACT_ID, session, USER_A, USER_B } from '../../lib/testing/fixtures';
import { SessionRow } from '../plan/SessionRow';
import { CheckInPanel } from './CheckInPanel';
import { SESSION_MIN_MINUTES } from './rules';

jest.mock('expo-router', () => ({ useRouter: () => ({ push: jest.fn(), replace: jest.fn(), back: jest.fn() }) }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/checkin', () => ({
  ...jest.requireActual('../../lib/api/checkin'),
  getSession: jest.fn(),
  startSession: jest.fn(),
  endSession: jest.fn(),
  approveSession: jest.fn(),
  disputeSession: jest.fn(),
}));

const BASE = 'http://api.synthetic.test';
const TZ = 'Europe/Copenhagen';
const SLOT = '2027-03-23T07:00:00Z';
const MINUTE = 60_000;
const bearer = opaque('access');
const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
let client: QueryClient;

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

function element(s: PlannedSession, now: number, weekStatus = 'locked') {
  return <CheckInPanel session={s} pactId={PACT_ID} tz={TZ} weekStatus={weekStatus} myId={USER_A} now={now} />;
}

function panel(s: PlannedSession, now: number, weekStatus = 'locked') {
  return render(element(s, now, weekStatus), { wrapper });
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

const planned = session({ slot_start_at: SLOT });
const live = (startedAt: string) => session({ slot_start_at: SLOT, status: 'live', check_in_mode: 'manual', started_at: startedAt });

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ authed: async (call) => call(bearer) });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the check-in panel: Start', () => {
  checkEachTest({ header: false });
  it('offers Start from the slot start, with no photo, and starts the session by id', async () => {
    mocked.startSession.mockResolvedValue(live(SLOT));
    await panel(planned, Date.parse(SLOT));
    expect(screen.getByText(da.checkin.noPhoto)).toBeTruthy();
    await press(`checkin-start-${planned.id}`);
    expect(mocked.startSession).toHaveBeenCalledWith(BASE, bearer, planned.id);
    await waitFor(() => expect(screen.getByText(da.checkin.started)).toBeTruthy());
    expect(screen.queryByTestId(`checkin-start-${planned.id}`)).toBeNull();
  });

  it('on iOS, speaks "Session started" once when it appears, and nothing on mount (slice wp8-a11y-pass-1)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    mocked.startSession.mockResolvedValue(live(SLOT));
    await panel(planned, Date.parse(SLOT));
    expect(announce).not.toHaveBeenCalled();
    await press(`checkin-start-${planned.id}`);
    await waitFor(() => expect(screen.getByText(da.checkin.started)).toBeTruthy());
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledWith(da.checkin.started);
    announce.mockRestore();
    os.restore();
  });

  it('before the slot says when it can start, and offers no Start', async () => {
    await panel(planned, Date.parse(SLOT) - MINUTE);
    expect(screen.getByText(da.checkin.notYet.replace('{{time}}', '08:00'))).toBeTruthy();
    expect(screen.queryByTestId(`checkin-start-${planned.id}`)).toBeNull();
  });

  it('after the day end offers nothing', async () => {
    await panel(planned, Date.parse('2027-03-23T23:00:00Z'));
    expect(screen.queryByTestId(`checkin-panel-${planned.id}`)).toBeNull();
  });

  it('in a week that is not locked offers nothing', async () => {
    await panel(planned, Date.parse(SLOT), 'succeeded');
    expect(screen.queryByTestId(`checkin-panel-${planned.id}`)).toBeNull();
  });

  it.each([
    ['da', da],
    ['en', en],
  ] as const)('a refused Start (409 too_early) shows its words (%s)', async (locale, c) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(locale);
    });
    mocked.startSession.mockRejectedValue(new ApiError('http', 'x', 409, 'too_early'));
    await panel(planned, Date.parse(SLOT));
    await press(`checkin-start-${planned.id}`);
    await waitFor(() => expect(screen.getByText(c.checkin.refusal.too_early)).toBeTruthy());
    expect(screen.getByTestId(`checkin-start-${planned.id}`)).toBeTruthy();
  });

  it('offline says nothing was sent', async () => {
    mocked.startSession.mockRejectedValue(new ApiError('network', 'offline'));
    await panel(planned, Date.parse(SLOT));
    await press(`checkin-start-${planned.id}`);
    await waitFor(() => expect(screen.getByText(da.checkin.refusal.network)).toBeTruthy());
  });

  it('a disputed session can be started once more, with the re-proof line and the reason', async () => {
    const disputed = session({ slot_start_at: SLOT, status: 'disputed', reproof_count: 0, dispute_reason: 'synthetic reason' });
    await panel(disputed, Date.parse(SLOT) + 60 * MINUTE);
    expect(screen.getByText(da.checkin.reproof)).toBeTruthy();
    expect(screen.getByTestId(`checkin-start-${disputed.id}`)).toBeTruthy();
  });

  // Round-2 review, RT4: the confirmation of an accepted Start lasts only until the session's status moves on, so it
  // does not stay for the whole session and never hides the re-proof's Start of the same, still mounted, panel.
  it('the started line goes once the session runs, and a later re-proof offers Start again without a remount', async () => {
    mocked.startSession.mockResolvedValue(live(SLOT));
    const view = await panel(planned, Date.parse(SLOT));
    await press(`checkin-start-${planned.id}`);
    await waitFor(() => expect(screen.getByText(da.checkin.started)).toBeTruthy());
    await view.rerender(element(live(SLOT), Date.parse(SLOT) + 20 * MINUTE));
    expect(screen.queryByText(da.checkin.started)).toBeNull();
    expect(screen.getByTestId(`checkin-end-${planned.id}`)).toBeTruthy();
    // The tick ended it at the longest session; the partner disputed it; the one re-proof is still in its day.
    const submitted = { ...live(SLOT), status: 'submitted', ended_at: '2027-03-23T11:00:00Z' };
    await view.rerender(element(submitted, Date.parse('2027-03-23T11:05:00Z')));
    expect(screen.queryByTestId(`checkin-panel-${planned.id}`)).toBeNull();
    const disputed = { ...submitted, status: 'disputed', reproof_count: 0, dispute_reason: 'synthetic reason' };
    await view.rerender(element(disputed, Date.parse('2027-03-23T12:00:00Z')));
    expect(screen.getByTestId(`checkin-start-${planned.id}`)).toBeTruthy();
    expect(screen.queryByText(da.checkin.started)).toBeNull();
  });

  it('a session disputed after its re-proof offers nothing', async () => {
    const again = session({ slot_start_at: SLOT, status: 'disputed', reproof_count: 1 });
    await panel(again, Date.parse(SLOT) + 60 * MINUTE);
    expect(screen.queryByTestId(`checkin-start-${again.id}`)).toBeNull();
  });
});

describe('the check-in panel: running and End', () => {
  checkEachTest({ header: false });
  it('a live session shows since when, the minutes and when it ends by itself, and End submits it', async () => {
    const s = live(SLOT);
    mocked.endSession.mockResolvedValue({ ...s, status: 'submitted', ended_at: '2027-03-23T07:45:00Z' });
    await panel(s, Date.parse(SLOT) + 45 * MINUTE);
    expect(screen.getByText(da.checkin.running.replace('{{time}}', '08:00'))).toBeTruthy();
    expect(screen.getByText(da.checkin.elapsed_other.replace('{{count}}', '45'))).toBeTruthy();
    expect(screen.getByText(da.checkin.runningUntil.replace('{{time}}', '12:00'))).toBeTruthy();
    expect(screen.queryByTestId(`checkin-under-minimum-${s.id}`)).toBeNull();
    await press(`checkin-end-${s.id}`);
    expect(mocked.endSession).toHaveBeenCalledWith(BASE, bearer, s.id);
    await waitFor(() => expect(screen.getByText(da.checkin.ended)).toBeTruthy());
    expect(screen.queryByTestId(`checkin-end-${s.id}`)).toBeNull();
  });

  it('on iOS, speaks "Session ended" once when it appears, and nothing on mount (slice wp8-a11y-pass-1)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    const s = live(SLOT);
    mocked.endSession.mockResolvedValue({ ...s, status: 'submitted', ended_at: '2027-03-23T07:45:00Z' });
    await panel(s, Date.parse(SLOT) + 45 * MINUTE);
    expect(announce).not.toHaveBeenCalled();
    await press(`checkin-end-${s.id}`);
    await waitFor(() => expect(screen.getByText(da.checkin.ended)).toBeTruthy());
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledWith(da.checkin.ended);
    announce.mockRestore();
    os.restore();
  });

  it('below the minimum warns that ending now counts as missed', async () => {
    const s = live(SLOT);
    await panel(s, Date.parse(SLOT) + 5 * MINUTE);
    expect(screen.getByText(da.checkin.underMinimum.replace('{{count}}', String(SESSION_MIN_MINUTES)))).toBeTruthy();
    expect(screen.getByTestId(`checkin-end-${s.id}`)).toBeTruthy();
    // Round-2 review, RT3: the warning reads at body size and bold, never as one more label.
    const warn = StyleSheet.flatten(screen.getByTestId(`checkin-under-minimum-${s.id}`).props.style);
    expect(warn.fontWeight).toBe('700');
    const label = StyleSheet.flatten(screen.getByText(da.checkin.elapsed_other.replace('{{count}}', '5')).props.style);
    expect(warn.fontSize).toBeGreaterThan(label.fontSize as number);
  });

  it('a refused End (409 window_closed) shows its words', async () => {
    const s = live(SLOT);
    mocked.endSession.mockRejectedValue(new ApiError('http', 'x', 409, 'window_closed'));
    await panel(s, Date.parse(SLOT) + 30 * MINUTE);
    await press(`checkin-end-${s.id}`);
    await waitFor(() => expect(screen.getByText(da.checkin.refusal.window_closed)).toBeTruthy());
  });

  it.each(['submitted', 'verified', 'missed'])('a %s session shows no panel', async (status) => {
    const s = session({ slot_start_at: SLOT, status });
    await panel(s, Date.parse(SLOT) + 30 * MINUTE);
    expect(screen.queryByTestId(`checkin-panel-${s.id}`)).toBeNull();
  });
});

describe('the check-in panel is mounted on my rows only', () => {
  checkEachTest({ header: false });
  it("my partner's planned session in the window offers no Start", async () => {
    const theirs = session({ id: 'partner-1', user_id: USER_B, slot_start_at: SLOT });
    await render(
      <SessionRow
        session={theirs}
        own={[]}
        weekStart="2027-03-22"
        weekStatus="locked"
        pactId={PACT_ID}
        tz={TZ}
        myId={USER_A}
        partnerName="user-synthetic-b"
        now={Date.parse(SLOT)}
        used={0}
      />,
      { wrapper },
    );
    expect(screen.getByTestId('plan-session-partner-1')).toBeTruthy();
    expect(screen.queryByTestId('checkin-panel-partner-1')).toBeNull();
    expect(screen.queryByTestId('checkin-start-partner-1')).toBeNull();
  });
});
