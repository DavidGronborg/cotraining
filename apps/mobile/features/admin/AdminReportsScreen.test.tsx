// Screen 25, the admin queue (W10, wp9-report-block-admin): the sign-in state, the list in the server's order with the
// Overdue and On hold markers, Close (an outcome first), Hold and Release, a 404 on the queue that drops the admin
// token and shows the sign-in again, and a 404 on a command that is a gone report (W10 decision 13). Every value is
// synthetic; no case reaches a network.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import * as api from '../../lib/api/admin';
import { ApiError } from '../../lib/api/http';
import { useAdminSession } from '../../lib/auth/admin-session';
import { appleAvailability, signInWithApple } from '../../lib/auth/providers/apple';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { adminReport, opaque } from '../../lib/testing/fixtures';
import { nowMs } from '../plan/clock';
import AdminReportsScreen from './AdminReportsScreen';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/admin', () => ({
  ...jest.requireActual('../../lib/api/admin'),
  adminSignIn: jest.fn(),
  listReports: jest.fn(),
  closeReport: jest.fn(),
  placeHold: jest.fn(),
  releaseHold: jest.fn(),
}));
jest.mock('../../lib/auth/providers/apple', () => ({ appleAvailability: jest.fn(), signInWithApple: jest.fn() }));
// Google is not configured unless a case sets it up (rework round 2: the Google admin path, review F-m15).
let mockGoogle: { availability: string; ready: boolean; signIn: jest.Mock } = {
  availability: 'not-configured',
  ready: false,
  signIn: jest.fn(),
};
jest.mock('../../lib/auth/providers/google', () => ({
  googleAvailability: () => mockGoogle.availability,
  useGoogleSignIn: () => ({ ready: mockGoogle.ready, signIn: mockGoogle.signIn }),
}));
jest.mock('../plan/clock', () => ({ nowMs: jest.fn() }));

const mocked = api as jest.Mocked<typeof api>;
const mockedApple = appleAvailability as jest.MockedFunction<typeof appleAvailability>;
const mockedAppleSignIn = signInWithApple as jest.MockedFunction<typeof signInWithApple>;
const mockedNow = nowMs as jest.MockedFunction<typeof nowMs>;
const NOW = Date.parse('2026-12-28T10:00:00Z');
const LIFETIME_S = 900;
const token = opaque('admin-access');
let client: QueryClient;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </SafeAreaProvider>
  );
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

function signedIn() {
  useAdminSession.getState().set(token, LIFETIME_S, NOW);
}

const OLDER = adminReport({ id: 'report-demo-1', overdue: true, due_at: '2026-12-28T09:00:00Z' });
const NEWER = adminReport({ id: 'report-demo-2', target_kind: 'session', reason: 'unsafe', on_hold: true });
const CLOSED = adminReport({ id: 'report-demo-3', status: 'closed', outcome: 'no_action', closed_at: '2026-12-28T08:00:00Z' });

beforeEach(() => {
  jest.clearAllMocks();
  mockGoogle = { availability: 'not-configured', ready: false, signIn: jest.fn() };
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  mockedNow.mockReturnValue(NOW);
  mockedApple.mockResolvedValue('ready');
  mocked.listReports.mockResolvedValue([OLDER, NEWER, CLOSED]);
});

afterEach(async () => {
  client.clear();
  useAdminSession.getState().clear();
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the admin queue (screen 25)', () => {
  checkEachTest();

  it('without an admin token offers only the admin sign-in and reads nothing', async () => {
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-apple')).toBeTruthy());
    expect(screen.getByRole('header', { name: da.admin.title })).toBeTruthy();
    expect(screen.getByText(da.admin.signInLead)).toBeTruthy();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.admin.signInApple]);
    expect(mocked.listReports).not.toHaveBeenCalled();
  });

  it('says so when no admin sign-in is set up on the device', async () => {
    mockedApple.mockResolvedValue('not-configured');
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.admin.notSetUp)).toBeTruthy());
    expect(screen.queryAllByRole('button')).toHaveLength(0);
  });

  it('signs in with Apple, keeps the token in memory and lists the queue', async () => {
    mockedAppleSignIn.mockResolvedValue({
      kind: 'credential',
      credential: { provider: 'apple', idToken: opaque('id-token'), nonce: 'n' },
    });
    mocked.adminSignIn.mockResolvedValue({ access_token: token, token_type: 'bearer', expires_in: LIFETIME_S });
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-apple')).toBeTruthy());
    await press('admin-apple');
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    expect(mocked.adminSignIn.mock.calls[0][1]).toEqual({ provider: 'apple', id_token: opaque('id-token'), nonce: 'n' });
    expect(useAdminSession.getState()).toMatchObject({ token, expiresAt: NOW + LIFETIME_S * 1000 });
    expect(mocked.listReports.mock.calls[0][1]).toBe(token);
  });

  it('signs in with Google when it is set up, and lists the queue', async () => {
    mockGoogle = {
      availability: 'ready',
      ready: true,
      signIn: jest.fn().mockResolvedValue({
        kind: 'credential',
        credential: { provider: 'google', idToken: opaque('google-id'), nonce: 'g' },
      }),
    };
    mockedApple.mockResolvedValue('not-configured');
    mocked.adminSignIn.mockResolvedValue({ access_token: token, token_type: 'bearer', expires_in: LIFETIME_S });
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByRole('button', { name: da.admin.signInGoogle })).toBeTruthy());
    expect(screen.queryByText(da.admin.notSetUp)).toBeNull();
    await userEvent.setup().press(screen.getByRole('button', { name: da.admin.signInGoogle }));
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    expect(mockGoogle.signIn).toHaveBeenCalledTimes(1);
    expect(mocked.adminSignIn.mock.calls[0][1]).toEqual({ provider: 'google', id_token: opaque('google-id'), nonce: 'g' });
    expect(useAdminSession.getState().token).toBe(token);
  });

  it('a refused sign-in says so and keeps no token', async () => {
    mockedAppleSignIn.mockResolvedValue({
      kind: 'credential',
      credential: { provider: 'apple', idToken: opaque('id-token'), nonce: 'n' },
    });
    mocked.adminSignIn.mockRejectedValue(new ApiError('not-found', 'not allow-listed', 404));
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-apple')).toBeTruthy());
    await press('admin-apple');
    await waitFor(() => expect(screen.getByText(da.admin.signInFailed)).toBeTruthy());
    expect(useAdminSession.getState().token).toBeNull();
  });

  it('lists the server order with the markers, metadata only', async () => {
    signedIn();
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    const rows = screen.getAllByTestId(/^admin-report-/).map((r) => r.props.testID);
    expect(rows).toEqual(['admin-report-report-demo-1', 'admin-report-report-demo-2', 'admin-report-report-demo-3']);
    expect(screen.getByTestId('admin-overdue-report-demo-1')).toBeTruthy();
    expect(screen.queryByTestId('admin-overdue-report-demo-2')).toBeNull();
    expect(screen.getByTestId('admin-on-hold-report-demo-2')).toBeTruthy();
    expect(screen.getAllByText(`${da.admin.kind.profile} · ${da.report.reason.harassment}`)).toHaveLength(2);
    expect(screen.getByText(`${da.admin.kind.session} · ${da.report.reason.unsafe}`)).toBeTruthy();
    expect(screen.getByText(`${da.admin.closed} · ${da.admin.outcome.no_action}`)).toBeTruthy();
    // A closed report offers no Close; every report offers Hold or Release.
    expect(screen.queryByTestId('admin-close-report-demo-3')).toBeNull();
    expect(screen.getByTestId('admin-hold-report-demo-2').props.accessibilityLabel).toBe(da.admin.release);
    expect(screen.getByTestId('admin-hold-report-demo-1').props.accessibilityLabel).toBe(da.admin.hold);
  });

  it('Close needs an outcome first, then closes with it and reads the queue again', async () => {
    signedIn();
    mocked.closeReport.mockResolvedValue({ ...OLDER, status: 'closed', outcome: 'action_taken' });
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    expect(screen.getByTestId('admin-close-report-demo-1').props.accessibilityState.disabled).toBe(true);
    // Pressing the disabled Close sends nothing (review F-m17).
    await press('admin-close-report-demo-1');
    expect(mocked.closeReport).not.toHaveBeenCalled();
    await press('admin-outcome-report-demo-1-action_taken');
    await press('admin-close-report-demo-1');
    await waitFor(() => expect(mocked.closeReport).toHaveBeenCalled());
    expect(mocked.closeReport.mock.calls[0].slice(1, 4)).toEqual([token, 'report-demo-1', 'action_taken']);
    await waitFor(() => expect(mocked.listReports).toHaveBeenCalledTimes(2));
  });

  it('Hold and Release go to the right report', async () => {
    signedIn();
    mocked.placeHold.mockResolvedValue({ ...OLDER, on_hold: true });
    mocked.releaseHold.mockResolvedValue({ ...NEWER, on_hold: false });
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    await press('admin-hold-report-demo-1');
    await waitFor(() => expect(mocked.placeHold).toHaveBeenCalled());
    expect(mocked.placeHold.mock.calls[0].slice(1, 3)).toEqual([token, 'report-demo-1']);
    await press('admin-hold-report-demo-2');
    await waitFor(() => expect(mocked.releaseHold).toHaveBeenCalled());
    expect(mocked.releaseHold.mock.calls[0].slice(1, 3)).toEqual([token, 'report-demo-2']);
  });

  it('a 404 from the queue drops the admin token and shows the sign-in again', async () => {
    signedIn();
    mocked.listReports.mockRejectedValue(new ApiError('not-found', 'no claim', 404));
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-sign-in')).toBeTruthy());
    expect(useAdminSession.getState().token).toBeNull();
  });

  it('a 404 from a command is a gone report: the row says so, the token stays and the queue is read again', async () => {
    signedIn();
    mocked.placeHold.mockRejectedValue(new ApiError('not-found', 'not found', 404));
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    mocked.listReports.mockResolvedValue([NEWER, CLOSED]); // the report is gone from the queue
    await press('admin-hold-report-demo-1');
    await waitFor(() => expect(mocked.listReports).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.queryByTestId('admin-report-report-demo-1')).toBeNull());
    expect(useAdminSession.getState().token).toBe(token);
    expect(screen.getByTestId('admin-queue')).toBeTruthy();
    expect(screen.queryByTestId('admin-sign-in')).toBeNull();
  });

  it('a 404 from a command when the claim is lost: the queue re-read answers 404, drops the token, shows the sign-in', async () => {
    signedIn();
    mocked.placeHold.mockRejectedValue(new ApiError('not-found', 'not found', 404));
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    mocked.listReports.mockRejectedValue(new ApiError('not-found', 'no claim', 404));
    await press('admin-hold-report-demo-1');
    await waitFor(() => expect(screen.getByTestId('admin-sign-in')).toBeTruthy());
    expect(useAdminSession.getState().token).toBeNull();
  });

  it('a 404 from a command on a report the re-read still lists shows the command-error line and keeps the token', async () => {
    signedIn();
    mocked.placeHold.mockRejectedValue(new ApiError('not-found', 'not found', 404));
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    await press('admin-hold-report-demo-1');
    await waitFor(() => expect(mocked.listReports).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.getByText(da.admin.commandError)).toBeTruthy());
    expect(screen.getByTestId('admin-report-report-demo-1')).toBeTruthy();
    expect(useAdminSession.getState().token).toBe(token);
  });

  it.each([
    ['a 409 (the report moved)', new ApiError('http', 'moved', 409, 'report_closed')],
    ['a 500', new ApiError('http', 'boom', 500)],
    ['no network', new ApiError('network', 'no answer')],
  ])('a command refused with %s says so on its row, keeps the token and reads the queue again', async (_name, err) => {
    signedIn();
    mocked.placeHold.mockRejectedValue(err);
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('admin-queue')).toBeTruthy());
    await press('admin-hold-report-demo-1');
    await waitFor(() => expect(screen.getByText(da.admin.commandError)).toBeTruthy());
    expect(screen.getAllByText(da.admin.commandError)).toHaveLength(1);
    expect(screen.getByTestId('admin-queue')).toBeTruthy();
    expect(useAdminSession.getState().token).toBe(token);
    await waitFor(() => expect(mocked.listReports).toHaveBeenCalledTimes(2));
  });

  it('a token past its expiry is not used: the sign-in says the session ended', async () => {
    useAdminSession.getState().set(token, LIFETIME_S, NOW - LIFETIME_S * 1000);
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(da.admin.expired)).toBeTruthy());
    expect(mocked.listReports).not.toHaveBeenCalled();
  });

  it('an error with Retry, then empty, in English', async () => {
    signedIn();
    mocked.listReports.mockRejectedValue(new ApiError('http', 'boom', 500));
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<AdminReportsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByText(en.admin.loadError)).toBeTruthy());
    expect(useAdminSession.getState().token).toBe(token); // not a 404: the token stays
    mocked.listReports.mockResolvedValue([]);
    await userEvent.setup().press(screen.getByRole('button', { name: en.retry }));
    await waitFor(() => expect(screen.getByText(en.admin.empty)).toBeTruthy());
  });
});
