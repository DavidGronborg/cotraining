// Screen 22, Download my data (W11, wp9-retract-and-retention-mobile): the note with the kept hours, one request with
// the bearer, the ready line with its expiry (announced on iOS), the file opened only through an injected opener,
// expired with Request again, and the refusals with Retry. No case reaches a network; every id is synthetic.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';

import { type ExportResponse, requestExport } from '../../lib/api/account';
import { ApiError } from '../../lib/api/http';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import { DownloadDataPanel } from './DownloadDataPanel';
import { ExportFileContext, type ExportFileOpener } from './export-file';
import { EXPORT_TTL_HOURS } from './rules';
import { expiryText } from './view';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/account', () => ({ ...jest.requireActual('../../lib/api/account'), requestExport: jest.fn() }));

const mocked = requestExport as jest.MockedFunction<typeof requestExport>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');
const EXPORT_ID = '00000000-0000-7000-8000-0000000000e2';
/** Far ahead and long past, so the device clock never decides a case. */
const FUTURE = '2099-01-01T10:00:00Z';
const PAST = '2000-01-01T10:00:00Z';
let client: QueryClient;
let opener: ExportFileOpener | null;

function exp(overrides: Partial<ExportResponse> = {}): ExportResponse {
  return {
    export_id: EXPORT_ID,
    status: 'ready',
    created_at: '2026-12-29T10:00:00Z',
    expires_at: FUTURE,
    size_bytes: 2048,
    ...overrides,
  };
}

function wrapper({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={client}>
      <ExportFileContext.Provider value={opener}>{children}</ExportFileContext.Provider>
    </QueryClientProvider>
  );
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

function readyText(template: string, language: string): string {
  return template.replaceAll('{{until}}', expiryText(FUTURE, language));
}

beforeEach(() => {
  jest.clearAllMocks();
  opener = null;
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  useSession.setState({ status: 'signed-in', authed: async (call) => call(bearer) });
  mocked.mockResolvedValue(exp());
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('Download my data (screen 22)', () => {
  checkEachTest({ header: false });

  it('says what the file holds and how long it is kept, and sends nothing yet', async () => {
    await render(<DownloadDataPanel />, { wrapper });
    const note = da.accountData.export.note.replaceAll('{{hours}}', String(EXPORT_TTL_HOURS));
    expect(note).toContain(String(EXPORT_TTL_HOURS));
    expect(screen.getByText(note)).toBeTruthy();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.accountData.export.action]);
    expect(mocked).not.toHaveBeenCalled();
  });

  it('requests once with the bearer and shows the ready line; with no opener it says the app cannot open it yet', async () => {
    await render(<DownloadDataPanel />, { wrapper });
    await press('account-export-request');
    await waitFor(() => expect(screen.getByText(readyText(da.accountData.export.ready, 'da'))).toBeTruthy());
    expect(mocked).toHaveBeenCalledTimes(1);
    expect(mocked.mock.calls[0].slice(0, 2)).toEqual(['http://api.synthetic.test', bearer]);
    expect(screen.getByText(da.accountData.export.notHere)).toBeTruthy();
    expect(screen.queryByTestId('account-export-open')).toBeNull();
    expect(screen.getByText(readyText(da.accountData.export.ready, 'da')).props.accessibilityLiveRegion).toBe('polite');
  });

  it('with an opener, Open hands it the export id', async () => {
    const fake = jest.fn(async (_id: string) => {});
    opener = fake;
    await render(<DownloadDataPanel />, { wrapper });
    await press('account-export-request');
    await waitFor(() => expect(screen.getByTestId('account-export-open')).toBeTruthy());
    expect(screen.queryByText(da.accountData.export.notHere)).toBeNull();
    await press('account-export-open');
    expect(fake).toHaveBeenCalledTimes(1);
    expect(fake).toHaveBeenCalledWith(EXPORT_ID);
  });

  it('on iOS, speaks the ready line once when it appears', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear();
    await render(<DownloadDataPanel />, { wrapper });
    expect(announce).not.toHaveBeenCalled();
    await press('account-export-request');
    const words = readyText(da.accountData.export.ready, 'da');
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(announce).toHaveBeenCalledWith(words);
    announce.mockRestore();
    os.restore();
  });

  it.each([
    ['the API says expired', exp({ status: 'expired' })],
    ['expires_at has passed', exp({ expires_at: PAST })],
  ])('expired when %s, and Request again asks again', async (_name, answer) => {
    mocked.mockResolvedValueOnce(answer);
    await render(<DownloadDataPanel />, { wrapper });
    await press('account-export-request');
    await waitFor(() => expect(screen.getByText(da.accountData.export.expired)).toBeTruthy());
    expect(screen.queryByTestId('account-export-ready')).toBeNull();
    await press('account-export-again');
    await waitFor(() => expect(mocked).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.getByTestId('account-export-ready')).toBeTruthy());
  });

  it.each([
    [new ApiError('unavailable', 'not ready', 503), da.accountData.export.unavailable],
    [new ApiError('network', 'no answer'), da.accountData.export.offline],
    [new ApiError('http', 'boom', 500), da.accountData.export.error],
  ])('a refusal says so, and Retry asks again (%#)', async (err, words) => {
    mocked.mockRejectedValueOnce(err);
    await render(<DownloadDataPanel />, { wrapper });
    await press('account-export-request');
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(screen.getByRole('button', { name: da.retry })).toBeTruthy();
    await press('account-export-retry');
    await waitFor(() => expect(screen.getByTestId('account-export-ready')).toBeTruthy());
    expect(mocked).toHaveBeenCalledTimes(2);
  });

  it('reads in English', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<DownloadDataPanel />, { wrapper });
    expect(screen.getByRole('button', { name: en.accountData.export.action })).toBeTruthy();
    await press('account-export-request');
    await waitFor(() => expect(screen.getByText(readyText(en.accountData.export.ready, 'en'))).toBeTruthy());
    expect(screen.getByText(en.accountData.export.notHere)).toBeTruthy();
  });
});
