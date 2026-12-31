// The camera session route (`/session/[session]`, screens 7 to 10 and 14, W15a). Negative controls: with the default
// camera permission (no adapter) the screen says camera sessions are not in this app yet and no Start is offered or
// sent (round-1 review, F-M3); an adapter that is not granted goes to Camera needed and sends nothing (AC-9.5); the
// grant path returns to the sheet and starts; the Start body carries the sheet's version and locale; the screen never
// renders a moment, even when the server's answer carries one (F-m3). Also: the consent sheet's Start key waits for the checkbox; a refused Start says its
// words; the live phase sets the pill's store to `off`; End waits for the minimum and sends the landed End; the
// load states. No case reaches a network: the check-in and pact apis are mocked.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import * as checkin from '../../lib/api/checkin';
import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { useLiveStore } from '../../lib/live/live-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { me, opaque, pact, session, twoMembers } from '../../lib/testing/fixtures';
import { SESSION_MIN_MINUTES } from '../checkin/rules';
import { nowMs } from '../plan/clock';
import { MEDIA_RETENTION_DAYS, SESSION_CONSENT_TEXT_VERSION } from '../pact/rules';
import { type CameraPermission, CameraPermissionProvider } from './permission';
import { PLANNED_MINUTES_DEFAULT } from './rules';
import SessionScreen from './SessionScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
let mockParams: { session?: string } = {};
jest.mock('expo-router', () => {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { cloneElement } = require('react');
  return {
    useRouter: () => mockRouter,
    useLocalSearchParams: () => mockParams,
    Link: ({ children, href }: { children: never; href: string }) => cloneElement(children, { href, onPress: () => mockRouter.push(href) }),
  };
});
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
jest.mock('../../lib/api/checkin', () => ({
  ...jest.requireActual('../../lib/api/checkin'),
  getSession: jest.fn(),
  startSession: jest.fn(),
  startCameraSession: jest.fn(),
  endSession: jest.fn(),
}));
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const BASE = 'http://api.synthetic.test';
const ID = 'synthetic-session-1';
const SLOT = '2027-03-23T07:00:00Z';
const MINUTE = 60_000;
const bearer = opaque('access');
const mocked = checkin as jest.Mocked<typeof checkin>;
const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
const realAuthed = useSession.getState().authed;
let client: QueryClient;
let permission: CameraPermission | null;

const granting: CameraPermission = {
  available: true,
  status: async () => 'granted',
  request: async () => 'granted',
  openSettings: async () => {},
};

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  const inner = <QueryClientProvider client={client}>{children}</QueryClientProvider>;
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      {permission === null ? inner : <CameraPermissionProvider permission={permission}>{inner}</CameraPermissionProvider>}
    </SafeAreaProvider>
  );
}

const planned = () => session({ id: ID, slot_start_at: SLOT });
const live = (startedAt = SLOT) => session({ id: ID, slot_start_at: SLOT, status: 'live', check_in_mode: 'camera', started_at: startedAt });

/** The server's answer to the camera Start: the session is live from then on, also when it is read again. */
function startsLive() {
  mocked.startCameraSession.mockImplementation(async () => {
    mocked.getSession.mockResolvedValue(live());
    return live();
  });
}

/** Moment fields a server must never send, injected so the never-renders control can fail (F-m3). */
const LEAK = { moments: [{ fire_at: '2027-03-23T07:12:00Z', moment: 'synthetic-moment-1' }], moment_count: 3, next_moment_at: '2027-03-23T07:12:00Z' };

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

/** Pre-start, then the consent sheet with its box ticked. */
async function toConsentAgreed() {
  await waitFor(() => expect(screen.getByTestId('session-pre-start')).toBeTruthy());
  await press('session-start-camera');
  await userEvent.setup().press(screen.getByRole('checkbox'));
}

beforeEach(() => {
  jest.clearAllMocks();
  permission = granting;
  mockParams = { session: ID };
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedNow.mockReturnValue(Date.parse(SLOT));
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
  mocked.getSession.mockResolvedValue(planned());
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
  await act(async () => {
    useLiveStore.getState().endLive();
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the camera session: negative controls', () => {
  checkEachTest();
  it('with the default camera permission (no adapter) it says so plainly, offers no camera Start and sends none', async () => {
    permission = null;
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-no-camera')).toBeTruthy());
    expect(screen.getByText(da.session.noCamera)).toBeTruthy();
    expect(screen.queryByTestId('session-start-camera')).toBeNull();
    expect(screen.queryByTestId('session-consent')).toBeNull();
    expect(screen.queryByText(da.session.camera.blocked)).toBeNull();
    await press('session-today');
    expect(mockRouter.replace).toHaveBeenCalledWith('/');
    expect(mocked.startCameraSession).not.toHaveBeenCalled();
    expect(mocked.startSession).not.toHaveBeenCalled();
  });

  it('AC-9.5: an adapter that is not granted goes to Camera needed, and the Start is never sent', async () => {
    permission = { available: true, status: async () => 'undetermined', request: async () => 'blocked', openSettings: async () => {} };
    await render(<SessionScreen />, { wrapper });
    await toConsentAgreed();
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByTestId('session-camera-needed')).toBeTruthy());
    expect(mocked.startCameraSession).not.toHaveBeenCalled();
    expect(mocked.startSession).not.toHaveBeenCalled();
    // Blocked by the OS: Open Settings, and still no way to start without the camera.
    await press('session-camera-allow');
    await waitFor(() => expect(screen.getByTestId('session-camera-settings')).toBeTruthy());
    expect(screen.queryByTestId('session-consent-start')).toBeNull();
    expect(mocked.startCameraSession).not.toHaveBeenCalled();
  });

  it('the grant path: undetermined, Allow camera granted, back to the sheet, then the Start (F-m7)', async () => {
    let granted = false;
    permission = {
      available: true,
      status: async () => (granted ? 'granted' : 'undetermined'),
      request: async () => {
        granted = true;
        return 'granted';
      },
      openSettings: async () => {},
    };
    startsLive();
    await render(<SessionScreen />, { wrapper });
    await toConsentAgreed();
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByTestId('session-camera-needed')).toBeTruthy());
    expect(mocked.startCameraSession).not.toHaveBeenCalled();
    await press('session-camera-allow');
    await waitFor(() => expect(screen.getByTestId('session-consent')).toBeTruthy());
    // The sheet is a fresh agreement: ticked again, then Start session.
    await userEvent.setup().press(screen.getByRole('checkbox'));
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    expect(mocked.startCameraSession).toHaveBeenCalledTimes(1);
    expect(mocked.startCameraSession.mock.calls[0][3].consent_version).toBe(SESSION_CONSENT_TEXT_VERSION);
  });

  it("one press sends one camera Start: the sheet's Start is busy while the permission is read (F-m11)", async () => {
    let resolveStatus: (value: 'granted') => void = () => {};
    const status = jest.fn(() => new Promise<'granted'>((resolve) => (resolveStatus = resolve)));
    permission = { available: true, status, request: async () => 'granted', openSettings: async () => {} };
    startsLive();
    await render(<SessionScreen />, { wrapper });
    await toConsentAgreed();
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByTestId('session-consent-start').props.accessibilityState.busy).toBe(true));
    await press('session-consent-start');
    expect(status).toHaveBeenCalledTimes(1);
    await act(async () => resolveStatus('granted'));
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    expect(mocked.startCameraSession).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['da', da],
    ['en', en],
  ] as const)('the Start carries the planned length and the sheet version in the shown language (%s)', async (locale, c) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(locale);
    });
    permission = granting;
    startsLive();
    await render(<SessionScreen />, { wrapper });
    await toConsentAgreed();
    expect(screen.getByText(c.session.consent.row4.replace('{{days}}', String(MEDIA_RETENTION_DAYS)))).toBeTruthy();
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    expect(mocked.startCameraSession).toHaveBeenCalledWith(BASE, bearer, ID, {
      planned_minutes: PLANNED_MINUTES_DEFAULT,
      consent_version: SESSION_CONSENT_TEXT_VERSION,
      consent_locale: locale,
    });
    expect(mocked.startSession).not.toHaveBeenCalled();
  });

  it('never renders a moment, its time or a count, even when the server answer carries one', async () => {
    permission = granting;
    mocked.startCameraSession.mockImplementation(async () => {
      const leaky = { ...live(), ...LEAK } as ReturnType<typeof live>;
      mocked.getSession.mockResolvedValue(leaky);
      return leaky;
    });
    await render(<SessionScreen />, { wrapper });
    await toConsentAgreed();
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    const text = JSON.stringify(screen.toJSON());
    expect(text).not.toMatch(/moment|fire_at/i);
    expect(text).not.toContain('synthetic-moment-1');
    expect(text).not.toContain('07:12');
    expect(screen.queryByTestId('session-cue')).toBeNull();
  });
});

describe('the camera session: pre-start and the consent sheet (screen 7)', () => {
  checkEachTest();
  it('offers the planned lengths and sends the one picked', async () => {
    permission = granting;
    startsLive();
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-pre-start')).toBeTruthy());
    expect(screen.getByTestId(`session-planned-${PLANNED_MINUTES_DEFAULT}`).props.accessibilityState).toEqual({ checked: true });
    await press('session-planned-60');
    await toConsentAgreed();
    await press('session-consent-start');
    await waitFor(() => expect(mocked.startCameraSession).toHaveBeenCalled());
    expect(mocked.startCameraSession.mock.calls[0][3].planned_minutes).toBe(60);
  });

  it('keeps Start session disabled until the box is ticked, and unticks it on every opening', async () => {
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-pre-start')).toBeTruthy());
    await press('session-start-camera');
    expect(screen.getByTestId('session-consent-start').props.accessibilityState).toMatchObject({ disabled: true });
    await userEvent.setup().press(screen.getByRole('checkbox'));
    expect(screen.getByTestId('session-consent-start').props.accessibilityState).toMatchObject({ disabled: false });
    await press('session-consent-back');
    await press('session-start-camera');
    expect(screen.getByRole('checkbox').props.accessibilityState).toEqual({ checked: false });
  });

  it("names the partner in row 3 and offers How snaps work and Pause the pact", async () => {
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-pre-start')).toBeTruthy());
    await press('session-start-camera');
    expect(screen.getByText(da.session.consent.row3.replace('{{partner}}', 'user-synthetic-b'))).toBeTruthy();
    expect(screen.getByText(da.session.consent.row6)).toBeTruthy();
    await press('session-pause-pact');
    expect(mockRouter.push).toHaveBeenCalledWith('/pact');
  });

  it.each([
    ['live_session', da.session.refusal.running],
    ['window_closed', da.session.otherDay],
    ['consent_required', da.session.refusal.start],
  ])('a Start refused %s says it', async (code, words) => {
    permission = granting;
    mocked.startCameraSession.mockRejectedValue(new ApiError('http', 'x', 409, code));
    await render(<SessionScreen />, { wrapper });
    await toConsentAgreed();
    await press('session-consent-start');
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(screen.getByTestId('session-consent-start')).toBeTruthy();
  });
});

describe('the camera session: live and end (screens 9 and 14)', () => {
  checkEachTest();
  it('a live camera session opens on screen 9 with the pill store set to off', async () => {
    mocked.getSession.mockResolvedValue(live());
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    expect(useLiveStore.getState()).toMatchObject({ status: 'live', indicator: 'off' });
    expect(screen.getByText(da.session.live.strip)).toBeTruthy();
  });

  it('End is disabled below the minimum, with "Ends unlock at" the minimum', async () => {
    mocked.getSession.mockResolvedValue(live());
    mockedNow.mockReturnValue(Date.parse(SLOT) + (SESSION_MIN_MINUTES - 1) * MINUTE);
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    expect(screen.getByTestId('session-live-end').props.accessibilityState).toMatchObject({ disabled: true });
    expect(screen.getByText(da.session.live.endsUnlock.replace('{{minutes}}', String(SESSION_MIN_MINUTES)))).toBeTruthy();
    await press('session-live-end');
    expect(mocked.endSession).not.toHaveBeenCalled();
  });

  it('from the minimum, End sends the landed End and shows Sent with the minutes', async () => {
    mocked.getSession.mockResolvedValue(live());
    const ended = session({ ...live(), status: 'submitted', ended_at: '2027-03-23T07:40:00Z' });
    mockedNow.mockReturnValue(Date.parse(SLOT) + 40 * MINUTE);
    mocked.endSession.mockResolvedValue(ended);
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-live-end').props.accessibilityState).toMatchObject({ disabled: false }));
    await press('session-live-end');
    expect(mocked.endSession).toHaveBeenCalledWith(BASE, bearer, ID);
    await waitFor(() => expect(screen.getByTestId('session-end-sent')).toBeTruthy());
    expect(screen.getByText(da.session.end.minutes.replace('{{minutes}}', '40'))).toBeTruthy();
    expect(useLiveStore.getState().status).toBe('idle');
  });

  it('a failed End offers Retry, which sends again', async () => {
    mocked.getSession.mockResolvedValue(live());
    mockedNow.mockReturnValue(Date.parse(SLOT) + 30 * MINUTE);
    mocked.endSession.mockRejectedValueOnce(new ApiError('network', 'offline'));
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-live')).toBeTruthy());
    await press('session-live-end');
    await waitFor(() => expect(screen.getByTestId('session-end-error')).toBeTruthy());
    mocked.endSession.mockResolvedValue(session({ ...live(), status: 'submitted', ended_at: '2027-03-23T07:30:00Z' }));
    await press('session-end-retry');
    await waitFor(() => expect(screen.getByTestId('session-end-sent')).toBeTruthy());
    expect(mocked.endSession).toHaveBeenCalledTimes(2);
  });
});

describe('the camera session: states', () => {
  checkEachTest();
  it('my camera session that is no longer live ends the live store, so the pill goes (F-m1)', async () => {
    await act(async () => {
      useLiveStore.getState().startLive();
    });
    mocked.getSession.mockResolvedValue(
      session({ id: ID, slot_start_at: SLOT, status: 'disputed', check_in_mode: 'camera', started_at: SLOT, ended_at: '2027-03-23T07:40:00Z' }),
    );
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-unavailable-not-startable')).toBeTruthy());
    expect(screen.queryByTestId('session-end-sent')).toBeNull();
    expect(useLiveStore.getState().status).toBe('idle');
  });

  it("my partner's camera session that is not live leaves my pill as it is (F-m12)", async () => {
    await act(async () => {
      useLiveStore.getState().startLive();
    });
    mocked.getSession.mockResolvedValue(
      session({ id: ID, user_id: twoMembers()[1].user_id, status: 'submitted', check_in_mode: 'camera', started_at: SLOT }),
    );
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-unavailable-not-startable')).toBeTruthy());
    expect(useLiveStore.getState().status).toBe('live');
  });

  it('a session after its day says it is for another day', async () => {
    mockedNow.mockReturnValue(Date.parse('2027-03-23T23:30:00Z'));
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.session.otherDay)).toBeTruthy());
  });

  it('a missing session says so with a key to Today', async () => {
    mocked.getSession.mockRejectedValue(new ApiError('not-found', 'x', 404));
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-not-found')).toBeTruthy());
    expect(screen.getByText(da.session.notFound)).toBeTruthy();
  });

  it('offline says so with Retry', async () => {
    mocked.getSession.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<SessionScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('session-offline')).toBeTruthy());
  });
});
