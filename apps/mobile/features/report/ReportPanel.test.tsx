// Screen 23, Report (W10, wp9-report-block-admin): inline, a closed list of reasons, the consequence stated, Cancel
// first, Report disabled until a reason is chosen, and a body of codes and an id only. No case reaches a network.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ApiError } from '../../lib/api/http';
import { fileReport } from '../../lib/api/report';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { opaque, USER_B } from '../../lib/testing/fixtures';
import { ReportPanel } from './ReportPanel';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/report', () => ({ ...jest.requireActual('../../lib/api/report'), fileReport: jest.fn() }));

const mocked = fileReport as jest.MockedFunction<typeof fileReport>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');
const NAME = 'user-synthetic-b';
let client: QueryClient;

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  useSession.setState({ status: 'signed-in', authed: async (call) => call(bearer) });
  mocked.mockResolvedValue({ id: 'report-demo-1' });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the report panel (screen 23)', () => {
  checkEachTest({ header: false });

  it('starts closed: one Report key, nothing sent', async () => {
    await render(<ReportPanel targetKind="profile" targetId={USER_B} name={NAME} />, { wrapper });
    expect(screen.getByRole('button', { name: da.report.action })).toBeTruthy();
    expect(screen.queryByTestId('report-panel')).toBeNull();
    expect(mocked).not.toHaveBeenCalled();
  });

  it('opens in place: the question, the reasons, the consequence, Cancel first and Report disabled', async () => {
    await render(<ReportPanel targetKind="profile" targetId={USER_B} name={NAME} />, { wrapper });
    await press('report-open');
    expect(screen.getByText(da.report.title.replace('{{name}}', NAME))).toBeTruthy();
    expect(screen.getByText(da.report.consequence.replace('{{name}}', NAME))).toBeTruthy();
    const radios = screen.getAllByRole('radio');
    expect(radios.map((r) => r.props.accessibilityLabel)).toEqual([
      da.report.reason.harassment,
      da.report.reason.unsafe,
      da.report.reason.other,
    ]);
    expect(radios.every((r) => r.props.accessibilityState.checked === false)).toBe(true);
    const buttons = screen.getAllByRole('button').map((b) => b.props.accessibilityLabel);
    expect(buttons).toEqual([da.report.cancel, da.report.action]); // the safe choice first
    expect(screen.getByTestId('report-confirm').props.accessibilityState.disabled).toBe(true);
    await press('report-confirm');
    expect(mocked).not.toHaveBeenCalled();
  });

  it('sends the chosen code and the id, never text, then says it is done', async () => {
    await render(<ReportPanel targetKind="profile" targetId={USER_B} name={NAME} />, { wrapper });
    await press('report-open');
    await press('report-reason-unsafe');
    expect(screen.getByTestId('report-reason-unsafe').props.accessibilityState.checked).toBe(true);
    await press('report-confirm');
    await waitFor(() => expect(screen.getByTestId('report-done')).toBeTruthy());
    expect(mocked).toHaveBeenCalledTimes(1);
    const [, sentBearer, body] = mocked.mock.calls[0];
    expect(sentBearer).toBe(bearer);
    expect(body).toEqual({ target_kind: 'profile', target_id: USER_B, reason: 'unsafe' });
    expect(screen.getByText(da.report.done)).toBeTruthy();
  });

  it('a session report asks about the session', async () => {
    await render(<ReportPanel targetKind="session" targetId="synthetic-session-1" name={NAME} />, { wrapper });
    await press('report-open');
    expect(screen.getByText(da.report.titleSession.replace('{{name}}', NAME))).toBeTruthy();
    await press('report-reason-other');
    await press('report-confirm');
    await waitFor(() => expect(mocked).toHaveBeenCalled());
    expect(mocked.mock.calls[0][2]).toEqual({ target_kind: 'session', target_id: 'synthetic-session-1', reason: 'other' });
  });

  it('Cancel closes it and sends nothing', async () => {
    await render(<ReportPanel targetKind="profile" targetId={USER_B} name={NAME} />, { wrapper });
    await press('report-open');
    await press('report-reason-harassment');
    await press('report-cancel');
    expect(screen.queryByTestId('report-panel')).toBeNull();
    expect(mocked).not.toHaveBeenCalled();
  });

  it.each([
    [new ApiError('network', 'no answer'), da.report.offline],
    [new ApiError('not-found', 'gone', 404), da.report.gone],
    [new ApiError('http', 'boom', 500), da.report.error],
  ])('a refusal says so and keeps the panel (%#)', async (err, words) => {
    mocked.mockRejectedValue(err);
    await render(<ReportPanel targetKind="profile" targetId={USER_B} name={NAME} />, { wrapper });
    await press('report-open');
    await press('report-reason-other');
    await press('report-confirm');
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(screen.getByTestId('report-panel')).toBeTruthy();
  });

  it('reads in English', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<ReportPanel targetKind="profile" targetId={USER_B} name={NAME} />, { wrapper });
    await press('report-open');
    expect(screen.getByText(en.report.consequence.replace('{{name}}', NAME))).toBeTruthy();
    expect(screen.getByRole('radio', { name: en.report.reason.harassment })).toBeTruthy();
  });
});
