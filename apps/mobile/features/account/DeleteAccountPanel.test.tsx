// Screen 22, Delete my account (W11, wp9-retract-and-retention-mobile): the confirmation states scope and the
// completion window (interpolated from rules.ts), Keep comes first and sends nothing, Delete sends once and then signs
// out once, and a refusal says so and keeps the confirmation open. The sign-out also runs when the panel unmounts
// before the 202 arrives (review RT10, RT13), a second press while the request runs sends nothing (RT14), and after a
// refusal a second press sends again (RT21). No case reaches a network.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { requestErasure } from '../../lib/api/account';
import { ApiError } from '../../lib/api/http';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import { DeleteAccountPanel } from './DeleteAccountPanel';
import { ERASURE_COMPLETION_DAYS } from './rules';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/account', () => ({ ...jest.requireActual('../../lib/api/account'), requestErasure: jest.fn() }));

const mocked = requestErasure as jest.MockedFunction<typeof requestErasure>;
const real = { authed: useSession.getState().authed, signOut: useSession.getState().signOut };
const bearer = opaque('access');
const REQUEST_ID = '00000000-0000-7000-8000-0000000000e1';
const signOut = jest.fn(async () => {});
let client: QueryClient;

function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

async function press(testID: string) {
  await userEvent.setup().press(screen.getByTestId(testID));
}

function confirmText(template: string): string {
  return template.replaceAll('{{days}}', String(ERASURE_COMPLETION_DAYS));
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  useSession.setState({ status: 'signed-in', authed: async (call) => call(bearer), signOut });
  mocked.mockResolvedValue({ erasure_request_id: REQUEST_ID });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', ...real });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('Delete my account (screen 22)', () => {
  checkEachTest({ header: false });

  it('closed, it shows only the action', async () => {
    await render(<DeleteAccountPanel />, { wrapper });
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.accountData.delete.action]);
    expect(screen.queryByTestId('account-delete-panel')).toBeNull();
  });

  it('asks first, stating scope and the days, with Keep first', async () => {
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    const words = confirmText(da.accountData.delete.confirm);
    expect(words).toContain(String(ERASURE_COMPLETION_DAYS));
    expect(screen.getByText(words)).toBeTruthy();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([
      da.accountData.delete.keep,
      da.accountData.delete.confirmAction,
    ]);
    expect(mocked).not.toHaveBeenCalled();
  });

  it('Keep closes it and sends nothing', async () => {
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-keep');
    expect(screen.queryByTestId('account-delete-panel')).toBeNull();
    expect(mocked).not.toHaveBeenCalled();
    expect(signOut).not.toHaveBeenCalled();
  });

  it('Delete sends once with the bearer, then signs out once', async () => {
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1));
    expect(mocked).toHaveBeenCalledTimes(1);
    expect(mocked.mock.calls[0].slice(0, 2)).toEqual(['http://api.synthetic.test', bearer]);
    expect(screen.queryByTestId('account-delete-panel')).toBeNull();
    expect(screen.queryByTestId('account-delete-open')).toBeNull();
  });

  it('is busy while the request runs', async () => {
    mocked.mockReturnValue(new Promise(() => {}));
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() =>
      expect(screen.getByTestId('account-delete-confirm').props.accessibilityState).toMatchObject({ busy: true }),
    );
    expect(signOut).not.toHaveBeenCalled();
  });

  it('Keep is off while the request runs, so the 202 still signs out (review RT1)', async () => {
    let answer: (value: { erasure_request_id: string }) => void = () => {};
    mocked.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() =>
      expect(screen.getByTestId('account-delete-keep').props.accessibilityState).toMatchObject({ disabled: true }),
    );
    await press('account-delete-keep');
    expect(screen.getByTestId('account-delete-panel')).toBeTruthy();
    await act(async () => {
      answer({ erasure_request_id: REQUEST_ID });
    });
    await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(screen.queryByTestId('account-delete-panel')).toBeNull());
    expect(mocked).toHaveBeenCalledTimes(1);
  });

  it('signs out after the 202 even when the panel has gone (review RT10, RT13)', async () => {
    let answer: (value: { erasure_request_id: string }) => void = () => {};
    mocked.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    const view = await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() =>
      expect(screen.getByTestId('account-delete-confirm').props.accessibilityState).toMatchObject({ busy: true }),
    );
    await view.unmount();
    await act(async () => {
      answer({ erasure_request_id: REQUEST_ID });
    });
    await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1));
    expect(mocked).toHaveBeenCalledTimes(1);
  });

  it('a second press while it runs sends nothing more (review RT14)', async () => {
    let answer: (value: { erasure_request_id: string }) => void = () => {};
    mocked.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() =>
      expect(screen.getByTestId('account-delete-confirm').props.accessibilityState).toMatchObject({ busy: true }),
    );
    await press('account-delete-confirm');
    expect(mocked).toHaveBeenCalledTimes(1);
    await act(async () => {
      answer({ erasure_request_id: REQUEST_ID });
    });
    await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1));
    expect(mocked).toHaveBeenCalledTimes(1);
  });

  it('after a refusal the member can press again (review RT21)', async () => {
    mocked.mockRejectedValueOnce(new ApiError('network', 'no answer'));
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() => expect(screen.getByText(da.accountData.delete.offline)).toBeTruthy());
    expect(signOut).not.toHaveBeenCalled();
    await press('account-delete-confirm');
    await waitFor(() => expect(signOut).toHaveBeenCalledTimes(1));
    expect(mocked).toHaveBeenCalledTimes(2);
    await waitFor(() => expect(screen.queryByTestId('account-delete-panel')).toBeNull());
  });

  it.each([
    [new ApiError('unavailable', 'not ready', 503), da.accountData.delete.unavailable],
    [new ApiError('network', 'no answer'), da.accountData.delete.offline],
    [new ApiError('http', 'boom', 500), da.accountData.delete.error],
  ])('a refusal says so, stays open and does not sign out (%#)', async (err, words) => {
    mocked.mockRejectedValue(err);
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    await press('account-delete-confirm');
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(screen.getByTestId('account-delete-panel')).toBeTruthy();
    expect(signOut).not.toHaveBeenCalled();
  });

  it('reads in English', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<DeleteAccountPanel />, { wrapper });
    await press('account-delete-open');
    expect(screen.getByText(confirmText(en.accountData.delete.confirm))).toBeTruthy();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([
      en.accountData.delete.keep,
      en.accountData.delete.confirmAction,
    ]);
  });
});
