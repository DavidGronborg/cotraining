// The camera Start's body and hook: the planned length, the session sheet's version and the app's current language,
// sent through the camera Start call (never the bodyless manual one).
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import * as checkin from '../../lib/api/checkin';
import { useSession } from '../../lib/auth/session';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { opaque, PACT_ID, session } from '../../lib/testing/fixtures';
import { SESSION_CONSENT_TEXT_VERSION } from '../pact/rules';
import { cameraStartBody, useCameraStart } from './queries';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/checkin', () => ({
  ...jest.requireActual('../../lib/api/checkin'),
  startSession: jest.fn(),
  startCameraSession: jest.fn(),
}));

const mocked = checkin as jest.Mocked<typeof checkin>;
const bearer = opaque('access');
const realAuthed = useSession.getState().authed;
let client: QueryClient;

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  useSession.setState({ authed: async (call) => call(bearer) });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the camera Start', () => {
  it('builds its body from the planned length, the sheet version and the current language', async () => {
    expect(cameraStartBody(45)).toEqual({ planned_minutes: 45, consent_version: SESSION_CONSENT_TEXT_VERSION, consent_locale: 'da' });
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(cameraStartBody(30).consent_locale).toBe('en');
    // The language the sheet was agreed in wins over the current one (F-m8).
    expect(cameraStartBody(30, 'da').consent_locale).toBe('da');
  });

  it('sends it through the camera Start, never the manual one', async () => {
    const answer = session({ status: 'live', check_in_mode: 'camera' });
    mocked.startCameraSession.mockResolvedValue(answer);
    const onSuccess = jest.fn();
    const { result } = await renderHook(() => useCameraStart(PACT_ID), { wrapper });
    await act(async () => {
      result.current.start(answer.id, 60, { onSuccess });
    });
    await waitFor(() => expect(onSuccess).toHaveBeenCalledTimes(1));
    expect(mocked.startCameraSession).toHaveBeenCalledWith('http://api.synthetic.test', bearer, answer.id, {
      planned_minutes: 60,
      consent_version: SESSION_CONSENT_TEXT_VERSION,
      consent_locale: 'da',
    });
    expect(mocked.startSession).not.toHaveBeenCalled();
  });

  it('sends the locale it is given, not the current language', async () => {
    mocked.startCameraSession.mockResolvedValue(session({ status: 'live', check_in_mode: 'camera' }));
    const { result } = await renderHook(() => useCameraStart(PACT_ID), { wrapper });
    await act(async () => {
      result.current.start('synthetic-session-2', 45, { locale: 'en' });
    });
    await waitFor(() => expect(mocked.startCameraSession).toHaveBeenCalled());
    expect(mocked.startCameraSession.mock.calls[0][3].consent_locale).toBe('en');
  });
});
