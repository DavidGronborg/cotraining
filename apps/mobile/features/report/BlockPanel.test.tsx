// Screen 23, Block (W10, wp9-report-block-admin): the decided confirmation words, Keep pact first, the block sent
// once, then a done line that keeps the pact until Done (Report stays reachable, review F-M2); Done reads the pacts
// list again and goes to Today. No case reaches a network.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import { AccessibilityInfo } from 'react-native';
import type { ReactNode } from 'react';

import { ApiError } from '../../lib/api/http';
import { blockPartner } from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { opaque, PACT_ID } from '../../lib/testing/fixtures';
import { PACTS_KEY } from '../pact/queries';
import { BlockPanel } from './BlockPanel';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), blockPartner: jest.fn() }));

const mocked = blockPartner as jest.MockedFunction<typeof blockPartner>;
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
  mocked.mockResolvedValue(undefined);
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the block panel (screen 23)', () => {
  checkEachTest({ header: false });

  it('asks in the decided words, with Keep pact first', async () => {
    await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    expect(screen.getByText(da.block.confirm.replaceAll('{{name}}', NAME))).toBeTruthy();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.block.keep, da.block.action]);
    expect(mocked).not.toHaveBeenCalled();
  });

  it('Keep pact closes it and sends nothing', async () => {
    await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    await press('block-keep');
    expect(screen.queryByTestId('block-panel')).toBeNull();
    expect(mocked).not.toHaveBeenCalled();
  });

  it('Block sends once and says so, keeping the pact until Done (review F-M2)', async () => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear();
    await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    await press('block-confirm');
    const words = da.block.done.replaceAll('{{name}}', NAME);
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(mocked).toHaveBeenCalledTimes(1);
    expect(mocked.mock.calls[0].slice(1, 3)).toEqual([bearer, PACT_ID]);
    // Nothing is read again and nobody navigates yet: the screen, and its Report, stay.
    expect(invalidate).not.toHaveBeenCalled();
    expect(mockRouter.replace).not.toHaveBeenCalled();
    expect(screen.queryByTestId('block-confirm')).toBeNull();
    expect(screen.getAllByRole('button').map((b) => b.props.accessibilityLabel)).toEqual([da.block.finish]);
    expect(announce).toHaveBeenCalledWith(words);
    announce.mockRestore();
  });

  it('Done reads the pacts again and goes to Today', async () => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    await press('block-confirm');
    await press('block-finish');
    await waitFor(() => expect(mockRouter.replace).toHaveBeenCalledWith('/'));
    expect(invalidate).toHaveBeenCalledWith({ queryKey: PACTS_KEY });
    expect(mocked).toHaveBeenCalledTimes(1);
  });

  it('leaving the screen after a block without Done still reads the pacts again', async () => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    const view = await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    await press('block-confirm');
    await waitFor(() => expect(screen.getByTestId('block-done')).toBeTruthy());
    expect(invalidate).not.toHaveBeenCalled();
    await act(async () => {
      view.unmount();
    });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: PACTS_KEY });
  });

  it('leaving without a block reads nothing again', async () => {
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    const view = await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    await act(async () => {
      view.unmount();
    });
    expect(invalidate).not.toHaveBeenCalled();
  });

  it.each([
    [new ApiError('network', 'no answer'), da.block.offline],
    [new ApiError('http', 'boom', 500), da.block.error],
  ])('a refusal says so and stays (%#)', async (err, words) => {
    mocked.mockRejectedValue(err);
    await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    await press('block-confirm');
    await waitFor(() => expect(screen.getByText(words)).toBeTruthy());
    expect(mockRouter.replace).not.toHaveBeenCalled();
  });

  it('reads in English', async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<BlockPanel pactId={PACT_ID} name={NAME} />, { wrapper });
    await press('block-open');
    expect(screen.getByText(en.block.confirm.replaceAll('{{name}}', NAME))).toBeTruthy();
    expect(screen.getByRole('button', { name: en.block.keep })).toBeTruthy();
  });
});
